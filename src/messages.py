"""User-facing text. Set BOT_LANGUAGE to choose the language (default: en)."""

import os

EN = {
    # Command and option descriptions (Discord allows up to 100 characters)
    "cmd_group": "Manage reminders",
    "cmd_add": "Create a reminder",
    "cmd_list": "List reminders",
    "cmd_edit": "Edit a reminder",
    "cmd_delete": "Delete a reminder",
    "opt_message": "Reminder text (up to 140 characters)",
    "opt_type": "Reminder type",
    "opt_at": "Date and time (for once): 2026/06/10 10:00, or 30m, 2h, 1d",
    "opt_time": "Time (for recurring reminders): HH:MM",
    "opt_days": "Days of the week (for weekly): Mon,Wed,Fri",
    "opt_day_of_month": "Day of the month (for monthly): 1-28",
    "opt_delete_id": "ID of the reminder to delete",
    "opt_edit_id": "ID of the reminder to edit",
    "opt_new_message": "New reminder text (up to 140 characters)",
    "opt_new_at": "New date and time (for once): 2026/06/10 10:00, or 30m, 2h",
    "opt_new_time": "New time (for recurring reminders): HH:MM",
    "opt_new_days": "New days of the week (for weekly): Mon,Wed,Fri",
    "opt_new_day_of_month": "New day of the month (for monthly): 1-28",
    # Responses
    "created": "✅ Reminder created\n{reminder}",
    "updated": "✅ Reminder updated\n{reminder}",
    "deleted": "✅ Deleted reminder ID {id}",
    "empty": "There are no reminders",
    "list_more": "…and {count} more",
    "not_found": "❌ Reminder ID {id} was not found",
    "at_required": "❌ Specify `at` (e.g. `30m`, `2026/06/10 10:00`)",
    "at_invalid": "❌ `at` is not in a valid format",
    "at_too_far": "❌ The date and time is too far in the future",
    "at_past": "❌ The date and time must be in the future",
    "time_required": "❌ Specify `time` (e.g. `09:00`)",
    "time_invalid": "❌ `time` is not in a valid format (HH:MM)",
    "days_required": "❌ Specify `days` (e.g. `Mon,Wed,Fri`)",
    "days_invalid": "❌ Invalid days: {days} (use Mon/Tue/Wed/Thu/Fri/Sat/Sun)",
    "day_of_month_invalid": "❌ Specify `day_of_month` from 1 to 28 (some months have no day 29, 30 or 31)",
    "option_unusable": "❌ {options} cannot be used with a `{type}` reminder. Usable options: {usable}",
    "edit_nothing": "❌ Specify what to change. Usable options for this `{type}` reminder: {usable}",
    # Reminder details
    "schedule_once": "Once: {at}",
    "schedule_daily": "Daily at {time}",
    "schedule_weekly": "Weekly on {days} at {time}",
    "schedule_monthly": "Monthly on day {day} at {time}",
    "schedule_unknown": "Unknown",
    "reminder": "**ID {id}** | {schedule}\nMessage: {message}",
    # Notification
    "notification": "⏰ Reminder: {message}",
}

JA = {
    "cmd_group": "リマインダー管理",
    "cmd_add": "リマインダーを作成します",
    "cmd_list": "リマインダー一覧を表示します",
    "cmd_edit": "リマインダーを編集します",
    "cmd_delete": "リマインダーを削除します",
    "opt_message": "リマインダーのメッセージ（140文字まで）",
    "opt_type": "種別",
    "opt_at": "日時 (once用): 2026/06/10 10:00 または 30m, 2h, 1d",
    "opt_time": "時刻 (繰り返し用): HH:MM",
    "opt_days": "曜日 (weekly用): Mon,Wed,Fri",
    "opt_day_of_month": "日 (monthly用): 1〜28",
    "opt_delete_id": "削除するリマインダーのID",
    "opt_edit_id": "編集するリマインダーのID",
    "opt_new_message": "新しいメッセージ（140文字まで）",
    "opt_new_at": "新しい日時 (once用): 2026/06/10 10:00 または 30m, 2h",
    "opt_new_time": "新しい時刻 (繰り返し用): HH:MM",
    "opt_new_days": "新しい曜日 (weekly用): Mon,Wed,Fri",
    "opt_new_day_of_month": "新しい日 (monthly用): 1〜28",
    "created": "✅ リマインダーを設定しました\n{reminder}",
    "updated": "✅ リマインダーを更新しました\n{reminder}",
    "deleted": "✅ ID {id} のリマインダーを削除しました",
    "empty": "リマインダーはありません",
    "list_more": "…ほか {count} 件",
    "not_found": "❌ ID {id} のリマインダーが見つかりません",
    "at_required": "❌ `at` を指定してください（例: `30m`, `2026/06/10 10:00`）",
    "at_invalid": "❌ `at` の形式が正しくありません",
    "at_too_far": "❌ 日時が先すぎます",
    "at_past": "❌ 過去の日時は指定できません",
    "time_required": "❌ `time` を指定してください（例: `09:00`）",
    "time_invalid": "❌ `time` の形式が正しくありません（HH:MM）",
    "days_required": "❌ `days` を指定してください（例: `Mon,Wed,Fri`）",
    "days_invalid": "❌ 無効な曜日: {days}（月/火/水/木/金/土/日 または Mon/Tue/Wed/Thu/Fri/Sat/Sun）",
    "day_of_month_invalid": "❌ `day_of_month` を 1〜28 で指定してください（29〜31日は、ない月があるため）",
    "option_unusable": "❌ {options} は `{type}` のリマインダーでは使えません。使える項目: {usable}",
    "edit_nothing": "❌ 変更する項目を指定してください。この `{type}` のリマインダーで使える項目: {usable}",
    "schedule_once": "一回限り: {at}",
    "schedule_daily": "毎日 {time}",
    "schedule_weekly": "毎週 {days} {time}",
    "schedule_monthly": "毎月{day}日 {time}",
    "schedule_unknown": "不明",
    "reminder": "**ID {id}** | {schedule}\nメッセージ: {message}",
    "notification": "⏰リマインダー: {message}",
}

LANGUAGES = {"en": EN, "ja": JA}

LANGUAGE = os.environ.get("BOT_LANGUAGE") or "en"
if LANGUAGE not in LANGUAGES:
    raise SystemExit(f"BOT_LANGUAGE must be one of {', '.join(LANGUAGES)}: {LANGUAGE!r}")


def t(key: str, **values) -> str:
    """Return the text for key in the selected language."""
    return LANGUAGES[LANGUAGE][key].format(**values)
