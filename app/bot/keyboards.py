from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

# callback_data format: "mod:<action>:<post_id>" — action in
# {approve, reject, edit, edit_text, edit_media, publish_now, schedule, back}
CALLBACK_PREFIX = "mod"


def moderation_keyboard(post_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✏️ Доработать", callback_data=f"{CALLBACK_PREFIX}:edit:{post_id}"),
                InlineKeyboardButton(text="✅ Опубликовать", callback_data=f"{CALLBACK_PREFIX}:approve:{post_id}"),
                InlineKeyboardButton(text="❌ Отказаться", callback_data=f"{CALLBACK_PREFIX}:reject:{post_id}"),
            ]
        ]
    )


def publish_choice_keyboard(post_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🚀 Сейчас", callback_data=f"{CALLBACK_PREFIX}:publish_now:{post_id}"),
                InlineKeyboardButton(text="🕒 По времени", callback_data=f"{CALLBACK_PREFIX}:schedule:{post_id}"),
                InlineKeyboardButton(text="◀️ Назад", callback_data=f"{CALLBACK_PREFIX}:back:{post_id}"),
            ]
        ]
    )


def edit_choice_keyboard(post_id: int) -> InlineKeyboardMarkup:
    """Shown after "✏️ Доработать" — moderator picks whether to replace the
    text or to add/remove media files before publishing."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Текст", callback_data=f"{CALLBACK_PREFIX}:edit_text:{post_id}"),
                InlineKeyboardButton(text="🖼 Фото/Видео", callback_data=f"{CALLBACK_PREFIX}:edit_media:{post_id}"),
            ],
            [InlineKeyboardButton(text="◀️ Назад", callback_data=f"{CALLBACK_PREFIX}:back:{post_id}")],
        ]
    )


# callback_data format: "medit:<action>:<post_id>[:<index>]" — action in
# {del, done}; <index> is the position of the item in post.raw_media, only
# present for "del".
MEDIA_EDIT_CALLBACK_PREFIX = "medit"

_MEDIA_KIND_RU = {"photo": "фото", "video": "видео"}


def media_edit_keyboard(post_id: int, media: list[dict] | None) -> InlineKeyboardMarkup:
    """One "delete" button per current media item (so the moderator can drop
    scraped media that failed to load) plus a "done" button to close the
    session — sending photos/videos while this keyboard is showing appends
    them instead, handled by the FSM message handler."""
    rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 Удалить {_MEDIA_KIND_RU.get(item.get('type', 'photo'), 'файл')} {i + 1}",
                callback_data=f"{MEDIA_EDIT_CALLBACK_PREFIX}:del:{post_id}:{i}",
            )
        ]
        for i, item in enumerate(media or [])
    ]
    rows.append(
        [InlineKeyboardButton(text="✅ Готово", callback_data=f"{MEDIA_EDIT_CALLBACK_PREFIX}:done:{post_id}")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


# callback_data format: "schedmod:<action>:<post_id>" — action in
# {reschedule, cancel, cancel_confirm, cancel_back}, shown on posts already in
# "scheduled" status (opened from the "🕒 Отложка" list).
SCHEDULED_MOD_CALLBACK_PREFIX = "schedmod"


def scheduled_post_keyboard(post_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🕒 Изменить время",
                    callback_data=f"{SCHEDULED_MOD_CALLBACK_PREFIX}:reschedule:{post_id}",
                ),
                InlineKeyboardButton(
                    text="❌ Отменить публикацию",
                    callback_data=f"{SCHEDULED_MOD_CALLBACK_PREFIX}:cancel:{post_id}",
                ),
            ]
        ]
    )


def scheduled_cancel_confirm_keyboard(post_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ Да, отменить",
                    callback_data=f"{SCHEDULED_MOD_CALLBACK_PREFIX}:cancel_confirm:{post_id}",
                ),
                InlineKeyboardButton(
                    text="◀️ Назад", callback_data=f"{SCHEDULED_MOD_CALLBACK_PREFIX}:cancel_back:{post_id}"
                ),
            ]
        ]
    )


# callback_data format: "modall:<action>" — action in {confirm, cancel}
REJECT_ALL_CALLBACK_PREFIX = "modall"


def reject_all_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="❌ Да, отклонить все", callback_data=f"{REJECT_ALL_CALLBACK_PREFIX}:confirm"
                ),
                InlineKeyboardButton(text="Отмена", callback_data=f"{REJECT_ALL_CALLBACK_PREFIX}:cancel"),
            ]
        ]
    )


# Persistent menu shown at the bottom of the chat (not tied to any one message,
# unlike the inline keyboards above) — the bot's take on "tabs".
NEW_POSTS_BUTTON = "🆕 Новые"
SCHEDULED_BUTTON = "🕒 Отложка"
ALL_POSTS_BUTTON = "📋 Все посты"


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=NEW_POSTS_BUTTON), KeyboardButton(text=SCHEDULED_BUTTON)],
            [KeyboardButton(text=ALL_POSTS_BUTTON)],
        ],
        resize_keyboard=True,
    )


def post_list_keyboard(items: list[tuple[int, str]], callback_prefix: str) -> InlineKeyboardMarkup:
    """items: (post_id, label) pairs, one button per row. callback_data becomes
    '<callback_prefix>:<post_id>', e.g. callback_prefix="new:open" -> "new:open:123"."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=label, callback_data=f"{callback_prefix}:{post_id}")]
            for post_id, label in items
        ]
    )


# callback_data format: "all:open:<post_id>" (item rows, handled by the same
# handler as "new:open:<post_id>") and "all:page:<page>" (pagination nav).
ALL_POSTS_CALLBACK_PREFIX = "all"


def all_posts_keyboard(items: list[tuple[int, str]], page: int, total_pages: int) -> InlineKeyboardMarkup:
    """Full paginated "Все посты" list: one button per post, a prev/next nav
    row (only the buttons that make sense for the current page), and a
    trailing "reject all" row reusing the existing modall:ask confirmation
    flow (see reject_all_confirm_keyboard / handle_reject_all_callback)."""
    rows = [
        [InlineKeyboardButton(text=label, callback_data=f"{ALL_POSTS_CALLBACK_PREFIX}:open:{post_id}")]
        for post_id, label in items
    ]
    nav_row = []
    if page > 0:
        nav_row.append(
            InlineKeyboardButton(text="◀️ Пред", callback_data=f"{ALL_POSTS_CALLBACK_PREFIX}:page:{page - 1}")
        )
    if page < total_pages - 1:
        nav_row.append(
            InlineKeyboardButton(text="▶️ След", callback_data=f"{ALL_POSTS_CALLBACK_PREFIX}:page:{page + 1}")
        )
    if nav_row:
        rows.append(nav_row)
    rows.append([InlineKeyboardButton(text="❌ Отклонить все", callback_data=f"{REJECT_ALL_CALLBACK_PREFIX}:ask")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
