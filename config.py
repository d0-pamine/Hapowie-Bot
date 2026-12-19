"""
Hapoo Bot - Configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

# --- Telegram Bot Token ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# --- Admin User IDs ---
ADMIN_USER_IDS: list[int] = [
    int(x.strip()) for x in os.getenv("ADMIN_USER_IDS", "").split(",") if x.strip()
]

# --- Game Settings ---
BASE_COOLDOWN = 150
COOLDOWN_REDUCTION_PER_LEVEL = 10
MIN_COOLDOWN = 60
MIN_POINTS = 1
MAX_POINTS = 80
LEADERBOARD_SIZE = 10

# --- Level System (hops-based) ---
# LEVEL_HOPS[n] = hops needed to go from level n to n+1
LEVEL_HOPS = [
    0,    # placeholder (level 0)
    8,    # 1→2
    12,   # 2→3
    16,   # 3→4
    20,   # 4→5
    25,   # 5→6
    30,   # 6→7
    36,   # 7→8
    42,   # 8→9
    49,   # 9→10
    56,   # 10→11
    64,   # 11→12
    72,   # 12→13
    81,   # 13→14
    90,   # 14→15
    100,  # 15→16
    110,  # 16→17
    121,  # 17→18
    132,  # 18→19
    144,  # 19→20
    156,  # 20→21
    169,  # 21→22
    182,  # 22→23
    196,  # 23→24
    210,  # 24→25
    225,  # 25→26
    240,  # 26→27
    256,  # 27→28
    272,  # 28→29
    289,  # 29→30
    306,  # 30→31
    324,  # 31→32
    342,  # 32→33
    361,  # 33→34
    380,  # 34→35
    400,  # 35→36
    420,  # 36→37
    441,  # 37→38
    462,  # 38→39
    484,  # 39→40
    506,  # 40→41
    529,  # 41→42
    552,  # 42→43
    576,  # 43→44
    600,  # 44→45
    625,  # 45→46
    650,  # 46→47
    676,  # 47→48
    702,  # 48→49
    729,  # 49→50
]

MAX_LEVEL = 50

# Level names and emojis
LEVEL_NAMES = {
    1:  ("توله\u200cهاپو تازه\u200cکار", "🐾"),
    2:  ("توله\u200cهاپو کنجکاو", "🐾"),
    3:  ("توله\u200cهاپو کنجکاو", "🐾"),
    4:  ("هاپو کوچولو", "🐶"),
    5:  ("هاپو کوچولو", "🐶"),
    6:  ("هاپو کوچولو", "🐶"),
    7:  ("هاپو پارکی", "🐕"),
    8:  ("هاپو پارکی", "🐕"),
    9:  ("هاپو پارکی", "🐕"),
    10: ("هاپو پارکی", "🐕"),
    11: ("هاپو محله\u200cای", "🦮"),
    12: ("هاپو محله\u200cای", "🦮"),
    13: ("هاپو محله\u200cای", "🦮"),
    14: ("هاپو محله\u200cای", "🦮"),
    15: ("هاپو محله\u200cای", "🦮"),
    16: ("هاپو وفادار", "🐕\u200d🦺"),
    17: ("هاپو وفادار", "🐕\u200d🦺"),
    18: ("هاپو وفادار", "🐕\u200d🦺"),
    19: ("هاپو وفادار", "🐕\u200d🦺"),
    20: ("هاپو وفادار", "🐕\u200d🦺"),
    21: ("هاپو نگهبان", "⭐"),
    22: ("هاپو نگهبان", "⭐"),
    23: ("هاپو نگهبان", "⭐"),
    24: ("هاپو نگهبان", "⭐"),
    25: ("هاپو نگهبان", "⭐"),
    26: ("هاپو قهرمان", "🏅"),
    27: ("هاپو قهرمان", "🏅"),
    28: ("هاپو قهرمان", "🏅"),
    29: ("هاپو قهرمان", "🏅"),
    30: ("هاپو قهرمان", "🏅"),
    31: ("هاپو افسانه\u200cای", "🌟"),
    32: ("هاپو افسانه\u200cای", "🌟"),
    33: ("هاپو افسانه\u200cای", "🌟"),
    34: ("هاپو افسانه\u200cای", "🌟"),
    35: ("هاپو افسانه\u200cای", "🌟"),
    36: ("هاپو اسطوره", "🏆"),
    37: ("هاپو اسطوره", "🏆"),
    38: ("هاپو اسطوره", "🏆"),
    39: ("هاپو اسطوره", "🏆"),
    40: ("هاپو اسطوره", "🏆"),
    41: ("هاپو سلطان", "👑"),
    42: ("هاپو سلطان", "👑"),
    43: ("هاپو سلطان", "👑"),
    44: ("هاپو سلطان", "👑"),
    45: ("هاپو سلطان", "👑"),
    46: ("هاپو افسانه (نهایی)", "🔥"),
    47: ("هاپو افسانه (نهایی)", "🔥"),
    48: ("هاپو افسانه (نهایی)", "🔥"),
    49: ("هاپو افسانه (نهایی)", "🔥"),
    50: ("هاپو افسانه (نهایی)", "🔥"),
}

# --- Booster System ---
BOOSTERS = {
    "هاپ سریع":    {"emoji": "⚡", "effect": "20% less cooldown", "duration": 600,  "price": 2000, "min_level": 2},
    "هاپ دقیق":    {"emoji": "🎯", "effect": "+20% high points",  "duration": 300,  "price": 1500, "min_level": 2},
    "هاپ طلایی":   {"emoji": "💰", "effect": "30% more points",   "duration": 300,  "price": 2500, "min_level": 3},
    "هاپ داغ":     {"emoji": "🔥", "effect": "10% jackpot chance", "duration": 180,  "price": 3000, "min_level": 5},
    "هاپ امن":     {"emoji": "🛡️", "effect": "50% points back",    "duration": 0,    "price": 1800, "min_level": 4, "uses": 1},
    "هاپ ستاره":   {"emoji": "⭐", "effect": "All boosters +10%",  "duration": 180,  "price": 4000, "min_level": 7},
}
BOOSTER_MAX_EFFECT = 0.30  # 30% cap

# --- PvP Games ---
PVP_BET_OPTIONS = [50, 100, 200, 500, 1000]
PVP_TIMEOUT = 60  # seconds

# --- Streak Multipliers ---
STREAK_MULTIPLIERS = {3: 1.5, 5: 2.0, 10: 0}
JACKPOT_POINTS = 500

# --- Daily Settings ---
DAILY_BONUS_MIN = 50
DAILY_BONUS_MAX = 100

# --- Mini-Game Costs ---
GUESS_NUMBER_COST = 10
GUESS_NUMBER_WIN = 50
COIN_FLIP_COST = 5
COIN_FLIP_WIN = 15
SLOT_MIN_BET = 10
BETTING_MIN = 10

# --- Shop Items ---
SHOP_ITEMS = {
    "کمان قرمز":    {"price": 200, "emoji": "🎀"},
    "تاج طلایی":    {"price": 500, "emoji": "👑"},
    "عینک آفتابی":  {"price": 300, "emoji": "🕶️"},
    "شال گردن":     {"price": 400, "emoji": "🧣"},
}

# --- Clan Settings ---
CLAN_CREATE_COST = 100
CLAN_MAX_NAME_LENGTH = 20

# --- NPC Settings ---
NPC_ENABLED = True
NPC_NAMES = [
    ("هاپوی کوچولو", "🐶"),
    ("هاپوی ملوس", "🦮"),
    ("هاپوی بازیگوش", "🐕"),
    ("هاپوی نگهبان", "🐕\u200d🦺"),
]
NPC_HOP_MIN_INTERVAL = 1800
NPC_HOP_MAX_INTERVAL = 3600

# --- Group Challenge ---
CHALLENGE_POINTS = 50000
CHALLENGE_REWARD = 200

# --- Runtime State ---
MAINTENANCE_MODE = False
CUSTOM_EVENT = None

# --- Quest Settings ---
QUEST_TYPES = [
    "امروز ۵ بار هاپ هاپ کن = ۵۰ امتیاز",
    "اولین هاپ امروز = ۲ برابر امتیاز",
    "به ۳ نفر مختلف هاپ هاپ کن = ۱۰۰ امتیاز",
    "امروز ۱۰ بار هاپ هاپ کن = ۱۵۰ امتیاز",
    "۳ روز پشت سر هاپ هاپ کن = ۲۰۰ امتیاز",
]
QUEST_REWARDS = [50, 0, 100, 150, 200]
QUEST_TARGETS = [5, 1, 3, 10, 3]
