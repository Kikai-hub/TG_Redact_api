"""Automatic moderation: publish queued posts without a human.

Every minute beat calls `auto_publish_next_post`. If auto mode is on and the
"next publish" time has come, it takes the oldest post that is waiting in
"moderated" AND was created today (in the configured timezone), enqueues it for
publishing and picks a random delay of auto_publish_min_minutes..
auto_publish_max_minutes (default 25-40) before the next one.

"Today" is what makes a new day start fresh: posts left over from yesterday are
never auto-published (the regular moderation_timeout_hours cleanup rejects them
later), so after midnight only new posts of the new day go out.
"""
import random
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app import models
from app.database import SessionLocal
from app.services import settings_store
from app.services.logging_service import log
from app.tasks.celery_app import celery_app
from app.tasks.publishing import publish_post


def _get_tz(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def _parse_dt(value) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _random_delay(db) -> timedelta:
    low = int(settings_store.get_setting(db, "auto_publish_min_minutes") or 25)
    high = int(settings_store.get_setting(db, "auto_publish_max_minutes") or 40)
    if high < low:
        low, high = high, low
    return timedelta(minutes=random.uniform(max(low, 1), max(high, 1)))


def _in_publish_window(db, local_now: datetime) -> bool:
    """True if local_now falls inside the daily publishing window (default 08-23).
    start == end means "all day"; start > end wraps past midnight."""
    start = int(settings_store.get_setting(db, "auto_publish_start_hour") or 0)
    end_raw = settings_store.get_setting(db, "auto_publish_end_hour")
    end = 24 if end_raw is None else int(end_raw)
    hour = local_now.hour
    if start == end:
        return True
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def _start_of_today_utc(now: datetime, tz: ZoneInfo) -> datetime:
    local_midnight = now.astimezone(tz).replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(timezone.utc)


@celery_app.task(name="app.tasks.auto_publish.auto_publish_next_post")
def auto_publish_next_post() -> None:
    db = SessionLocal()
    try:
        if not settings_store.get_setting(db, "auto_publish_enabled"):
            return

        now = datetime.now(timezone.utc)
        next_at = _parse_dt(settings_store.get_setting(db, "auto_publish_next_at"))
        if next_at is not None and now < next_at:
            return

        tz = _get_tz(settings_store.get_setting(db, "auto_publish_timezone"))
        if not _in_publish_window(db, now.astimezone(tz)):
            return  # night: wait for the window to open, nothing is lost
        day_start = _start_of_today_utc(now, tz)

        # Previous pick was never published (all retries failed) and is still
        # first in line: park it as an error so it can't block the queue forever.
        last_id = settings_store.get_setting(db, "auto_publish_last_post_id")
        if last_id:
            stuck = db.get(models.Post, last_id)
            if stuck is not None and stuck.status == models.PostStatus.moderated.value:
                stuck.status = models.PostStatus.error.value
                db.commit()
                log(
                    db, "error", f"Auto-publish: post {stuck.id} was not published, marked as error",
                    "auto_publish", {"post_id": stuck.id},
                )
            settings_store.set_setting(db, "auto_publish_last_post_id", None)

        post = (
            db.query(models.Post)
            .filter(models.Post.status == models.PostStatus.moderated.value, models.Post.created_at >= day_start)
            .order_by(models.Post.created_at.asc(), models.Post.id.asc())
            .first()
        )
        if post is None:
            # Nothing to publish yet: stay armed, so a new post goes out as
            # soon as it appears (next_at is only set after a real publish).
            return

        delay = _random_delay(db)
        settings_store.set_setting(db, "auto_publish_last_post_id", post.id)
        settings_store.set_setting(db, "auto_publish_next_at", (now + delay).isoformat())
        log(
            db, "info",
            f"Auto-publish: post {post.id} queued, next one in {int(delay.total_seconds() // 60)} min",
            "auto_publish", {"post_id": post.id},
        )
        try:
            publish_post.delay(post.id)
        except Exception as exc:
            # Broker unavailable: don't burn the pause / park the post for nothing.
            settings_store.set_setting(db, "auto_publish_last_post_id", None)
            settings_store.set_setting(db, "auto_publish_next_at", None)
            log(db, "error", f"Auto-publish: failed to enqueue post {post.id}: {exc}", "auto_publish", {"post_id": post.id})
    finally:
        db.close()
