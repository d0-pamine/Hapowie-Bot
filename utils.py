"""
Hapoo Bot - Utility helpers.
"""

import random
from datetime import datetime

from config import LEVEL_NAMES, SHOP_ITEMS, BOOSTERS


FUN_EMOJIS = ["🐕", "🎾", "🦴", "🐶", "🦮", "🐕\u200d🦺", "⭐", "🔥", "💫", "🍀"]


def random_emoji():
    return random.choice(FUN_EMOJIS)


def _get_field(obj, key, default=None):
    """Read a field from Telegram objects or DB rows/dicts."""
    try:
        keys = obj.keys()
    except AttributeError:
        return getattr(obj, key, default)
    return obj[key] if key in keys else default


def display_name(user):
    first_name = _get_field(user, "first_name")
    last_name = _get_field(user, "last_name")
    username = _get_field(user, "username")
    user_id = _get_field(user, "id") or _get_field(user, "user_id")
    parts = []
    if first_name:
        parts.append(first_name)
    if last_name:
        parts.append(last_name)
    return " ".join(parts) if parts else username or str(user_id)


def mention_name(user):
    name = display_name(user)
    return f"[{name}](tg://user?id={user.id})"


def format_points(pts):
    return f"{pts:,}"


def format_cooldown(seconds):
    if seconds <= 0:
        return "آماده‌ای! 🐕"
    m = int(seconds) // 60
    s = int(seconds) % 60
    if m > 0:
        return f"{m} دقیقه و {s} ثانیه"
    return f"{s} ثانیه"


def format_date(iso_str):
    if not iso_str:
        return "نامشخص"
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%Y/%m/%d")
    except (ValueError, TypeError):
        return iso_str


def persian_number(n):
    persian = "۰۱۲۳۴۵۶۷۸۹"
    return "".join(persian[int(d)] for d in str(n))


def format_accessory_name(name):
    info = SHOP_ITEMS.get(name)
    if info:
        return f"{info['emoji']} {name}"
    return name


def make_booster_keyboard():
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton(f"⚡ هاپ سریع (2,000)", callback_data="booster_هاپ سریع"),
         InlineKeyboardButton(f"💰 هاپ طلایی (2,500)", callback_data="booster_هاپ طلایی"),
         InlineKeyboardButton(f"🎯 هاپ دقیق (1,500)", callback_data="booster_هاپ دقیق")],
        [InlineKeyboardButton(f"🔥 هاپ داغ (3,000)", callback_data="booster_هاپ داغ"),
         InlineKeyboardButton(f"🛡️ هاپ امن (1,800)", callback_data="booster_هاپ امن"),
         InlineKeyboardButton(f"⭐ هاپ ستاره (4,000)", callback_data="booster_هاپ ستاره")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")],
    ]
    return InlineKeyboardMarkup(buttons)


def make_confirm_keyboard(booster_name):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton("✅ بله، فعال کن", callback_data=f"activate_{booster_name}")],
        [InlineKeyboardButton("❌ نه، منصرف شدم", callback_data="back_boosters")],
    ]
    return InlineKeyboardMarkup(buttons)


def make_pvp_bet_keyboard():
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [[InlineKeyboardButton(f"{b}", callback_data=f"bet_{b}") for b in [50, 100, 200]],
               [InlineKeyboardButton(f"{b}", callback_data=f"bet_{b}") for b in [500, 1000]]]
    return InlineKeyboardMarkup(buttons)


def make_pvp_accept_keyboard(game_id):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton("✅ قبول دعوت", callback_data=f"pvp_accept_{game_id}"),
         InlineKeyboardButton("❌ رد دعوت", callback_data=f"pvp_reject_{game_id}")],
    ]
    return InlineKeyboardMarkup(buttons)


def make_rps_keyboard(game_id):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton("🪨 سنگ", callback_data=f"rps_{game_id}_rock"),
         InlineKeyboardButton("📄 کاغذ", callback_data=f"rps_{game_id}_paper"),
         InlineKeyboardButton("✂️ قیچی", callback_data=f"rps_{game_id}_scissors")],
    ]
    return InlineKeyboardMarkup(buttons)


def make_dice_keyboard(game_id):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [[InlineKeyboardButton("🎲 تاس بنداز!", callback_data=f"dice_{game_id}")]]
    return InlineKeyboardMarkup(buttons)


def make_darts_keyboard(game_id):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [[InlineKeyboardButton("🎯 پرتاب کن!", callback_data=f"darts_{game_id}")]]
    return InlineKeyboardMarkup(buttons)


def make_post_game_keyboard(game_id):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton("🔄 بازی جدید", callback_data=f"newgame_{game_id}")],
        [InlineKeyboardButton("🔙 بازگشت", callback_data="back_main")],
    ]
    return InlineKeyboardMarkup(buttons)


def make_stats_keyboard():
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    buttons = [
        [InlineKeyboardButton("🔄 بروزرسانی آمار", callback_data="refresh_stats")],
        [InlineKeyboardButton("📊 لیدربورد لول", callback_data="level_leaderboard")],
    ]
    return InlineKeyboardMarkup(buttons)
