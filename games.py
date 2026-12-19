"""
Hapoo Bot - Games logic.
Solo mini-games and PvP system.
"""

import random
import database as db
from config import PVP_BET_OPTIONS


# ── Solo Games ───────────────────────────────────────────────

def play_dice_pvp(bet):
    """Two players roll dice. Returns (p1_score, p2_score)."""
    return random.randint(1, 6), random.randint(1, 6)


def play_rps(choice1, choice2):
    """Rock-Paper-Scissors. Returns 'p1', 'p2', or 'tie'."""
    if choice1 == choice2:
        return "tie"
    wins = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
    if wins.get(choice1) == choice2:
        return "p1"
    return "p2"


def play_darts():
    """Dart throw. Returns score 1-10."""
    return random.randint(1, 10)


def play_guess_number(user_id):
    from config import GUESS_NUMBER_COST
    if db.get_points(user_id) < GUESS_NUMBER_COST:
        return None, "❌ امتیاز کافی نداری!"
    db.remove_points(user_id, GUESS_NUMBER_COST)
    secret = random.randint(1, 10)
    return secret, None


def check_guess(user_id, guess):
    from config import GUESS_NUMBER_COST, GUESS_NUMBER_WIN
    if guess < 1 or guess > 10:
        return None, "عدد باید بین ۱ تا ۱۰ باشه!"
    secret = random.randint(1, 10)
    if guess == secret:
        db.add_points(user_id, GUESS_NUMBER_WIN)
        return True, f"🎉 آفرین! عدد {secret} درست بود! {GUESS_NUMBER_WIN} امتیاز گرفتی!"
    return False, f"😢 عدد درست {secret} بود!"


def play_coin_flip(user_id):
    from config import COIN_FLIP_COST, COIN_FLIP_WIN
    if db.get_points(user_id) < COIN_FLIP_COST:
        return None, "❌ امتیاز کافی نداری!"
    db.remove_points(user_id, COIN_FLIP_COST)
    if random.random() < 0.5:
        db.add_points(user_id, COIN_FLIP_WIN)
        return True, f"🪙 شیر اومد! {COIN_FLIP_WIN} امتیاز گرفتی! 🎉"
    return False, f"🪙 خط اومد! {COIN_FLIP_COST} امتیاز از دست رفت! 😢"


def play_slot_machine(user_id, bet):
    from config import SLOT_MIN_BET
    if bet < SLOT_MIN_BET:
        return None, f"❌ حداقل شرط {SLOT_MIN_BET} امتیازه!", ""
    if db.get_points(user_id) < bet:
        return None, "❌ امتیاز کافی نداری!", ""
    db.remove_points(user_id, bet)
    symbols = ["🎾", "🦴", "🐶"]
    s1, s2, s3 = random.choice(symbols), random.choice(symbols), random.choice(symbols)
    line = f"{s1}{s2}{s3}"
    if s1 == s2 == s3:
        mult = {"🐶": 10, "🦴": 5, "🎾": 3}.get(s1, 3)
        win = bet * mult
        db.add_points(user_id, win)
        msg = f"🎰 {line} — {win} امتیاز گرفتی!"
        return db.get_points(user_id), msg, line
    return db.get_points(user_id), f"🎰 {line} — باختی!", line


def play_bet(user_id, amount):
    from config import BETTING_MIN
    if amount < BETTING_MIN:
        return None, None, f"❌ حداقل شرط {BETTING_MIN} امتیازه!"
    if db.get_points(user_id) < amount:
        return None, None, "❌ امتیاز کافی نداری!"
    db.remove_points(user_id, amount)
    if random.random() < 0.5:
        db.add_points(user_id, amount * 2)
        return db.get_points(user_id), True, f"🎉 بردی! {amount * 2} امتیاز گرفتی!"
    return db.get_points(user_id), False, f"😢 باختی! {amount} امتیاز از دست رفت!"
