"""
Hapoo Bot - Clan/Guild system.
Create, join, leave clans. Clan leaderboard and stats.
"""

import random
import string

import database as db
from config import CLAN_CREATE_COST, CLAN_MAX_NAME_LENGTH


def _generate_clan_id():
    return "c_" + "".join(random.choices(string.ascii_lowercase + string.digits, k=8))


def create_clan(user_id, clan_name):
    """Create a new clan. Returns (success, message)."""
    if len(clan_name) > CLAN_MAX_NAME_LENGTH:
        return False, f"❌ نام تیم خیلی بلنده! حداکثر {CLAN_MAX_NAME_LENGTH} کاراکتر."
    if db.clan_exists(clan_name):
        return False, "❌ یه تیم با این نام قبلاً ساخته شده!"
    row = db.get_user(user_id)
    if row and row["clan_id"]:
        return False, "❌ تو قبلاً عضو یه تیمی! اول ترک کن."
    if db.get_points(user_id) < CLAN_CREATE_COST:
        return False, f"❌ برای ساخت تیم {CLAN_CREATE_COST} امتیاز لازمه!"
    db.remove_points(user_id, CLAN_CREATE_COST)
    clan_id = _generate_clan_id()
    db.create_clan(clan_id, clan_name, user_id)
    return True, f"🎉 تیم *{clan_name}* با موفقیت ساخته شد! {CLAN_CREATE_COST} امتیاز کم شد."


def join_clan(user_id, clan_name):
    """Join an existing clan."""
    row = db.get_user(user_id)
    if row and row["clan_id"]:
        return False, "❌ تو قبلاً عضو یه تیمی!"
    clan = db.get_clan_by_name(clan_name)
    if not clan:
        return False, "❌ تیمی با این نام پیدا نشد!"
    db.join_clan(user_id, clan["clan_id"])
    return True, f"🎉 به تیم *{clan_name}* پیوستی! 🐕"


def leave_clan(user_id):
    """Leave current clan."""
    row = db.get_user(user_id)
    if not row or not row["clan_id"]:
        return False, "❌ تو عضو هیچ تیمی نیستی!"
    clan = db.get_clan(row["clan_id"])
    clan_name = clan["name"] if clan else "نامشخص"
    if clan and clan["leader_id"] == user_id:
        members = db.get_clan_members(row["clan_id"])
        if len(members) > 1:
            return False, "❌ تو رهبر تیمی! اول رهبری رو به کسی بده یا تیم رو منحل کن."
        db.delete_clan(row["clan_id"])
        return True, f"💔 تیم *{clan_name}* منحل شد!"
    db.leave_clan(user_id)
    return True, f"💔 از تیم *{clan_name}* خارج شدی."


def clan_info(user_id):
    """Get clan info for a user."""
    row = db.get_user(user_id)
    if not row or not row["clan_id"]:
        return None, "❌ تو عضو هیچ تیمی نیستی! با «ساخت تیم [نام]» یه تیم بساز."
    clan = db.get_clan(row["clan_id"])
    if not clan:
        db.leave_clan(user_id)
        return None, "❌ تیم پیدا نشد!"
    members = db.get_clan_members(row["clan_id"])
    total_pts = db.get_clan_total_points(row["clan_id"])
    return clan, members, total_pts


def clan_leaderboard(limit=10):
    """Get top clans."""
    return db.top_clans(limit)
