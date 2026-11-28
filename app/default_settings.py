"""Default values seeded into the `settings` table on first startup.

The web admin can edit all of these at runtime; changes apply to the next
parsing/AI cycle without a restart (tasks re-read Settings from the DB).
"""

DEFAULT_PROMPT = (
    "Ты — профессиональный редактор шуточного новостного паблика. Перепиши сырую "
    "новость в лёгком, ироничном, неформальном тоне, как в популярных развлекательных "
    "телеграм-каналах, но пиши как опытный редактор: кратко и по делу, без вступлений, "
    "повторов и воды — читатель в Telegram не любит простыни текста. Используй уместную "
    "игру слов и сленг, но не искажай фактическую суть новости. Верни ответ СТРОГО в виде "
    "JSON без пояснений и без markdown-обрамления, по следующей схеме."
)

DEFAULT_EXAMPLE_FORMAT = {
    "title": "Короткий цепляющий заголовок, до 80 символов",
    "body": "Основная часть с лёгкой иронией — СТРОГО до 300 символов, только суть, без вступлений и воды",
    "comment": "Короткая ироничная подпись или забавный факт, до 100 символов (опционально)",
    "hashtags": "Ровно 3-4 хэштега через пробел, например: #новости #происшествия #россия",
    "mood_emoji": "Один эмодзи, отражающий настроение комментария — 😂 😱 🔥 😢 🤔 и т.п. (опционально)",
}

DEFAULTS: dict[str, object] = {
    "ai_prompt": DEFAULT_PROMPT,
    "ai_example_format": DEFAULT_EXAMPLE_FORMAT,
    "ai_model": "gpt-4o-mini",
    "ai_temperature": 0.9,
    "ai_max_tokens": 800,
    "target_channel_id": "",
    # Short name of a Telegram custom emoji pack (the part after
    # t.me/addemoji/) — empty disables the feature. When set, the bot looks
    # up a custom emoji from this pack matching the AI's "mood_emoji" and
    # embeds it into the post text via the <tg-emoji> HTML tag (see
    # app/services/telegram_sender.py).
    "emoji_pack_name": "",
    "parse_interval_minutes": 45,
    "dedup_window_days": 7,
    "max_posts_per_cycle": 50,
    # Posts sitting in "moderated" (awaiting a moderator) longer than this are
    # auto-rejected by app.tasks.cleanup.auto_reject_stale_moderated_posts —
    # 0 disables the check.
    "moderation_timeout_hours": 24,
    # Automatic moderation (app/tasks/auto_publish.py): publish the oldest
    # moderated post of the current day every min..max minutes, no human needed.
    "auto_publish_enabled": False,
    "auto_publish_min_minutes": 25,
    "auto_publish_max_minutes": 40,
    # Publishing window (local hour in auto_publish_timezone): posts go out only
    # from start (inclusive) to end (exclusive), i.e. 08:00-23:00, never at night.
    "auto_publish_start_hour": 8,
    "auto_publish_end_hour": 23,
    "auto_publish_timezone": "Europe/Moscow",  # defines where "a new day" starts
    "auto_publish_next_at": None,  # internal state: ISO time of the next allowed publish
    "auto_publish_last_post_id": None,  # internal state
    "update_requested": None,
}
# ai_provider / ai_api_base are seeded from the AI_PROVIDER / AI_API_BASE env
# vars in settings_store.ensure_defaults_seeded() instead of hardcoded here.
# telegram_bot_token / ai_api_key are secrets — see settings_store.SECRET_KEYS.
