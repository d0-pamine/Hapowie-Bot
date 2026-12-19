"""
Hapoo Bot - Booster system logic.
"""

import database as db
from config import BOOSTERS, BOOSTER_MAX_EFFECT


def get_available_boosters(user_level):
    """Return boosters the user can see based on level."""
    result = {}
    for name, info in BOOSTERS.items():
        if user_level >= info["min_level"]:
            result[name] = info
    return result


def can_buy_booster(user_id, booster_name, user_points, user_level):
    """Check if user can buy a booster."""
    if booster_name not in BOOSTERS:
        return False, "❌ این بوستر وجود نداره!"
    info = BOOSTERS[booster_name]
    if user_level < info["min_level"]:
        return False, f"❌ برای این بوستر حداقل لول {info['min_level']} لازمه!"
    if user_points < info["price"]:
        return False, f"❌ امتیاز کافی نداری! {info['price']} ⭐ لازمه."
    return True, ""


def apply_booster_effect(base_points, active_booster_name):
    """Apply booster effect to points earned. Returns modified points."""
    if not active_booster_name or active_booster_name not in BOOSTERS:
        return base_points
    info = BOOSTERS[active_booster_name]
    effect = info["effect"]
    if "30% more points" in effect:
        bonus = int(base_points * min(0.30, BOOSTER_MAX_EFFECT))
        return base_points + bonus
    elif "All boosters +10%" in effect:
        bonus = int(base_points * 0.10)
        return base_points + bonus
    return base_points


def get_cooldown_modifier(active_booster_name):
    """Returns cooldown multiplier from active booster. 1.0 = no change."""
    if not active_booster_name:
        return 1.0
    info = BOOSTERS.get(active_booster_name, {})
    effect = info.get("effect", "")
    if "20% less cooldown" in effect:
        return 0.80
    return 1.0


def get_jackpot_chance(active_booster_name):
    """Returns extra jackpot chance from booster."""
    if not active_booster_name:
        return 0.0
    info = BOOSTERS.get(active_booster_name, {})
    effect = info.get("effect", "")
    if "10% jackpot chance" in effect:
        return 0.10
    if "All boosters +10%" in effect:
        return 0.05
    return 0.0


def format_booster_status(booster_name, remaining_seconds):
    """Format active booster status with progress bar."""
    info = BOOSTERS.get(booster_name, {})
    emoji = info.get("emoji", "⚡")
    total_duration = info.get("duration", 180)
    if total_duration == 0:
        percentage = 100
    else:
        percentage = min(int(remaining_seconds / total_duration * 100), 100)
    filled = int(20 * percentage / 100)
    bar = "█" * filled + "░" * (20 - filled)
    minutes = int(remaining_seconds) // 60
    seconds = int(remaining_seconds) % 60
    return (
        f"{emoji} بوستر فعال: {booster_name}\n"
        f"[{bar}] {percentage}%\n"
        f"⏱️ زمان باقی‌مونده: {minutes} دقیقه و {seconds} ثانیه"
    )
