"""
Hapoo Bot - Database layer (SQLite).
"""

import sqlite3
import time
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

from config import (
    BASE_COOLDOWN, COOLDOWN_REDUCTION_PER_LEVEL, MIN_COOLDOWN,
    LEVEL_HOPS, MAX_LEVEL, LEVEL_NAMES,
)

DB_PATH = Path(__file__).parent / "hapoo.db"


@contextmanager
def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id       INTEGER PRIMARY KEY,
                username      TEXT,
                first_name    TEXT,
                last_name     TEXT,
                level         INTEGER DEFAULT 1,
                total_hops    INTEGER DEFAULT 0,
                last_hap      REAL    DEFAULT 0,
                join_date     TEXT,
                points        INTEGER DEFAULT 0,
                daily_streak  INTEGER DEFAULT 0,
                last_daily    REAL    DEFAULT 0,
                is_banned     INTEGER DEFAULT 0,
                streak        INTEGER DEFAULT 0,
                best_score    INTEGER DEFAULT 0,
                accessories   TEXT    DEFAULT '',
                equipped      TEXT    DEFAULT '',
                gift_daily    REAL    DEFAULT 0,
                gift_spent    INTEGER DEFAULT 0,
                clan_id       TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_boosters (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER,
                booster_name TEXT,
                quantity    INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS active_boosters (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER,
                booster_name  TEXT,
                activated_at  REAL,
                expires_at    REAL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS game_history (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                game_type    TEXT,
                player1_id   INTEGER,
                player2_id   INTEGER,
                bet_amount   INTEGER,
                winner_id    INTEGER,
                status       TEXT,
                created_at   REAL,
                completed_at REAL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS clans (
                clan_id    TEXT PRIMARY KEY,
                name       TEXT NOT NULL,
                leader_id  INTEGER NOT NULL,
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                record_type TEXT NOT NULL,
                user_id     INTEGER NOT NULL DEFAULT 0,
                value       INTEGER,
                username    TEXT,
                timestamp   REAL,
                PRIMARY KEY (record_type, user_id)
            )
        """)
        # Migrations for databases created by older versions.
        user_cols = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
        if "clan_id" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN clan_id TEXT")
        record_pk = [
            row["name"] for row in conn.execute("PRAGMA table_info(records)")
            if row["pk"]
        ]
        if record_pk != ["record_type", "user_id"]:
            conn.execute("""
                CREATE TABLE records_new (
                    record_type TEXT NOT NULL,
                    user_id     INTEGER NOT NULL DEFAULT 0,
                    value       INTEGER,
                    username    TEXT,
                    timestamp   REAL,
                    PRIMARY KEY (record_type, user_id)
                )
            """)
            conn.execute("""
                INSERT OR REPLACE INTO records_new (record_type, user_id, value, username, timestamp)
                SELECT record_type, COALESCE(user_id, 0), value, username, timestamp FROM records
            """)
            conn.execute("DROP TABLE records")
            conn.execute("ALTER TABLE records_new RENAME TO records")


def _now():
    return time.time()


# ── Level System ─────────────────────────────────────────────

def get_level(total_hops):
    """Calculate level from total hops."""
    cumulative = 0
    for lvl in range(1, MAX_LEVEL + 1):
        if lvl < len(LEVEL_HOPS):
            cumulative += LEVEL_HOPS[lvl]
        else:
            cumulative += 999999
        if total_hops < cumulative:
            return lvl
    return MAX_LEVEL


def get_level_name(level):
    return LEVEL_NAMES.get(level, LEVEL_NAMES[1])


def get_hop_progress(total_hops):
    """Returns (current_level, hops_in_level, hops_needed, percentage)."""
    level = get_level(total_hops)
    cumulative_before = 0
    for lvl in range(1, level):
        if lvl < len(LEVEL_HOPS):
            cumulative_before += LEVEL_HOPS[lvl]
    hops_needed = LEVEL_HOPS[level] if level < len(LEVEL_HOPS) else 0
    hops_in_level = total_hops - cumulative_before
    if hops_needed == 0:
        percentage = 100
    else:
        percentage = min(int(hops_in_level / hops_needed * 100), 100)
    return level, hops_in_level, hops_needed, percentage


def make_progress_bar(percentage, length=15):
    filled = int(length * percentage / 100)
    empty = length - filled
    return "█" * filled + "░" * empty


def get_cooldown_for_level(level):
    cooldown = BASE_COOLDOWN - (level - 1) * COOLDOWN_REDUCTION_PER_LEVEL
    return max(cooldown, MIN_COOLDOWN)


def check_level_up(user_id):
    """Check and apply level up. Returns new level name if leveled up."""
    row = get_user(user_id)
    if not row:
        return None
    new_level = get_level(row["total_hops"])
    if new_level > row["level"]:
        update_user(user_id, level=new_level)
        return new_level
    return None


# ── User CRUD ────────────────────────────────────────────────

def get_or_create_user(user_id, username=None, first_name=None, last_name=None):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users (user_id, username, first_name, last_name, level, join_date) VALUES (?,?,?,?,1,?)",
                (user_id, username, first_name, last_name, datetime.now().isoformat()),
            )
            return conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        conn.execute(
            "UPDATE users SET username=COALESCE(?,username), first_name=COALESCE(?,first_name), last_name=COALESCE(?,last_name) WHERE user_id=?",
            (username, first_name, last_name, user_id),
        )
        return row


def get_user(user_id):
    with _connect() as conn:
        return conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()


def update_user(user_id, **kwargs):
    if not kwargs:
        return
    sets = ", ".join(f"{k}=?" for k in kwargs)
    vals = list(kwargs.values()) + [user_id]
    with _connect() as conn:
        conn.execute(f"UPDATE users SET {sets} WHERE user_id=?", vals)


def is_banned(user_id):
    row = get_user(user_id)
    return row and row["is_banned"]


# ── Cooldown ─────────────────────────────────────────────────

def remaining_cooldown(user_id, modifier=1.0):
    row = get_user(user_id)
    if not row:
        return 0.0
    cd = get_cooldown_for_level(row["level"]) * modifier
    elapsed = _now() - row["last_hap"]
    return max(0.0, cd - elapsed)


def set_last_hap(user_id):
    update_user(user_id, last_hap=_now())


# ── Points ───────────────────────────────────────────────────

def add_points(user_id, amount):
    with _connect() as conn:
        conn.execute("UPDATE users SET points=points+? WHERE user_id=?", (amount, user_id))
        row = conn.execute("SELECT points FROM users WHERE user_id=?", (user_id,)).fetchone()
        return row["points"] if row else 0


def remove_points(user_id, amount):
    with _connect() as conn:
        conn.execute("UPDATE users SET points=MAX(0, points-?) WHERE user_id=?", (amount, user_id))
        row = conn.execute("SELECT points FROM users WHERE user_id=?", (user_id,)).fetchone()
        return row["points"] if row else 0


def get_points(user_id):
    row = get_user(user_id)
    return row["points"] if row else 0


# ── Hops ─────────────────────────────────────────────────────

def increment_hops(user_id, points=0):
    with _connect() as conn:
        conn.execute(
            "UPDATE users SET total_hops=total_hops+1, best_score=MAX(best_score,?) WHERE user_id=?",
            (points, user_id),
        )


# ── Rank / Leaderboard ───────────────────────────────────────

def get_user_rank(user_id):
    with _connect() as conn:
        row = conn.execute("""
            SELECT rank FROM (
                SELECT user_id, RANK() OVER (ORDER BY points DESC) AS rank FROM users
            ) WHERE user_id=?
        """, (user_id,)).fetchone()
        return row["rank"] if row else None


def user_count():
    with _connect() as conn:
        return conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]


def top_users(limit=10):
    with _connect() as conn:
        return conn.execute("SELECT * FROM users ORDER BY points DESC LIMIT ?", (limit,)).fetchall()


def top_users_by_level(limit=10):
    with _connect() as conn:
        return conn.execute("SELECT * FROM users ORDER BY level DESC, total_hops DESC LIMIT ?", (limit,)).fetchall()


# ── Streak ───────────────────────────────────────────────────

def get_streak(user_id):
    row = get_user(user_id)
    return row["streak"] if row else 0


def set_streak(user_id, val):
    update_user(user_id, streak=val)


def check_streak(user_id):
    row = get_user(user_id)
    if not row:
        return False
    cd = get_cooldown_for_level(row["level"])
    elapsed = _now() - row["last_hap"]
    return elapsed <= cd + 30


# ── Daily ────────────────────────────────────────────────────

def can_claim_daily(user_id):
    row = get_user(user_id)
    if not row:
        return True
    return _now() - row["last_daily"] >= 86400


def update_daily_streak(user_id):
    row = get_user(user_id)
    streak = row["daily_streak"] if row else 0
    update_user(user_id, daily_streak=streak + 1, last_daily=_now())
    return streak + 1


def get_daily_streak(user_id):
    row = get_user(user_id)
    return row["daily_streak"] if row else 0


# ── Booster System ───────────────────────────────────────────

def get_booster_quantity(user_id, booster_name):
    with _connect() as conn:
        row = conn.execute(
            "SELECT quantity FROM user_boosters WHERE user_id=? AND booster_name=?",
            (user_id, booster_name),
        ).fetchone()
        return row["quantity"] if row else 0


def buy_booster(user_id, booster_name):
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, quantity FROM user_boosters WHERE user_id=? AND booster_name=?",
            (user_id, booster_name),
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE user_boosters SET quantity=? WHERE id=?",
                (row["quantity"] + 1, row["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO user_boosters (user_id, booster_name, quantity) VALUES (?,?,1)",
                (user_id, booster_name),
            )


def use_booster(user_id, booster_name):
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, quantity FROM user_boosters WHERE user_id=? AND booster_name=?",
            (user_id, booster_name),
        ).fetchone()
        if not row or row["quantity"] <= 0:
            return False
        conn.execute("UPDATE user_boosters SET quantity=? WHERE id=?", (row["quantity"] - 1, row["id"]))
        return True


def get_user_boosters(user_id):
    with _connect() as conn:
        return conn.execute(
            "SELECT booster_name, quantity FROM user_boosters WHERE user_id=? AND quantity > 0",
            (user_id,),
        ).fetchall()


def get_active_booster(user_id):
    now = _now()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM active_boosters WHERE user_id=? AND expires_at > ? ORDER BY expires_at DESC LIMIT 1",
            (user_id, now),
        ).fetchone()
        return row


def activate_booster(user_id, booster_name, duration):
    now = _now()
    with _connect() as conn:
        # Remove any existing active booster
        conn.execute("DELETE FROM active_boosters WHERE user_id=?", (user_id,))
        conn.execute(
            "INSERT INTO active_boosters (user_id, booster_name, activated_at, expires_at) VALUES (?,?,?,?)",
            (user_id, booster_name, now, now + duration if duration > 0 else now + 999999),
        )


def has_active_booster(user_id, booster_name=None):
    now = _now()
    with _connect() as conn:
        if booster_name:
            row = conn.execute(
                "SELECT 1 FROM active_boosters WHERE user_id=? AND booster_name=? AND expires_at > ?",
                (user_id, booster_name, now),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT 1 FROM active_boosters WHERE user_id=? AND expires_at > ?",
                (user_id, now),
            ).fetchone()
        return row is not None


def get_active_booster_remaining(user_id):
    booster = get_active_booster(user_id)
    if not booster:
        return None, 0
    remaining = booster["expires_at"] - _now()
    if remaining <= 0:
        return None, 0
    return booster["booster_name"], remaining


# ── PvP Game History ─────────────────────────────────────────

def create_game(game_type, player1_id, player2_id, bet_amount):
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO game_history (game_type, player1_id, player2_id, bet_amount, status, created_at) VALUES (?,?,?,?,?,?)",
            (game_type, player1_id, player2_id, bet_amount, "pending", _now()),
        )
        return cursor.lastrowid


def complete_game(game_id, winner_id, status="completed"):
    with _connect() as conn:
        conn.execute(
            "UPDATE game_history SET winner_id=?, status=?, completed_at=? WHERE id=?",
            (winner_id, status, _now(), game_id),
        )


def get_game(game_id):
    with _connect() as conn:
        return conn.execute("SELECT * FROM game_history WHERE id=?", (game_id,)).fetchone()


# ── Gift System ──────────────────────────────────────────────

def record_gift(from_id, to_id, amount):
    with _connect() as conn:
        # Latest gift per sender; composite PK is (record_type, user_id).
        conn.execute(
            "INSERT OR REPLACE INTO records (record_type, user_id, value, username, timestamp) VALUES ('gift',?,?,?,?)",
            (from_id, amount, str(to_id), _now()),
        )


def gift_daily_spent(user_id):
    row = get_user(user_id)
    if not row:
        return 0
    if _now() - row["gift_daily"] >= 86400:
        update_user(user_id, gift_spent=0, gift_daily=_now())
        return 0
    return row["gift_spent"]


def update_gift_spent(user_id, amount):
    row = get_user(user_id)
    spent = row["gift_spent"] if row else 0
    update_user(user_id, gift_spent=spent + amount)


# ── Quests ───────────────────────────────────────────────────

def get_quest(user_id):
    today = datetime.now().strftime("%Y-%m-%d")
    with _connect() as conn:
        row = conn.execute("SELECT * FROM records WHERE record_type=? AND user_id=?", (f"quest_{today}", user_id)).fetchone()
        if row:
            return {"progress": row["value"], "claimed": row["username"] == "1"}
        return None


def advance_quest(user_id):
    today = datetime.now().strftime("%Y-%m-%d")
    key = f"quest_{today}"
    with _connect() as conn:
        row = conn.execute("SELECT * FROM records WHERE record_type=? AND user_id=?", (key, user_id)).fetchone()
        if row:
            conn.execute("UPDATE records SET value=? WHERE record_type=? AND user_id=?", (row["value"] + 1, key, user_id))
        else:
            conn.execute(
                "INSERT INTO records (record_type, user_id, value, username, timestamp) VALUES (?,?,1,0,?)",
                (key, user_id, _now()),
            )


# ── Records ──────────────────────────────────────────────────

def get_all_records():
    with _connect() as conn:
        return conn.execute(
            "SELECT * FROM records WHERE record_type IN ('best_score','total_hops') ORDER BY value DESC"
        ).fetchall()


def get_record(record_type):
    with _connect() as conn:
        return conn.execute("SELECT * FROM records WHERE record_type=?", (record_type,)).fetchone()


# ── Ban ──────────────────────────────────────────────────────

def ban_user(user_id):
    update_user(user_id, is_banned=1)


def unban_user(user_id):
    update_user(user_id, is_banned=0)


# ── Admin Stats ──────────────────────────────────────────────

def admin_stats():
    with _connect() as conn:
        total_users = conn.execute("SELECT COUNT(*) as c FROM users").fetchone()["c"]
        total_points = conn.execute("SELECT COALESCE(SUM(points),0) as s FROM users").fetchone()["s"]
        total_hops = conn.execute("SELECT COALESCE(SUM(total_hops),0) as s FROM users").fetchone()["s"]
        total_clans = conn.execute("SELECT COUNT(*) as c FROM clans").fetchone()["c"]
        banned = conn.execute("SELECT COUNT(*) as c FROM users WHERE is_banned=1").fetchone()["c"]
    return {
        "total_users": total_users,
        "total_points": total_points,
        "total_hops": total_hops,
        "total_clans": total_clans,
        "banned": banned,
    }


def reset_all_points():
    with _connect() as conn:
        conn.execute("UPDATE users SET points=0, streak=0, daily_streak=0")


# ── Shop / Accessories ───────────────────────────────────────

def buy_item(user_id, item_name):
    row = get_user(user_id)
    if not row:
        return False
    accessories = row["accessories"].split(",") if row["accessories"] else []
    if item_name in accessories:
        return "already_owned"
    accessories.append(item_name)
    update_user(user_id, accessories=",".join(accessories))
    return True


def equip_item(user_id, item_name):
    row = get_user(user_id)
    if not row:
        return False
    accessories = row["accessories"].split(",") if row["accessories"] else []
    if item_name not in accessories:
        return False
    update_user(user_id, equipped=item_name)
    return True


def get_equipped(user_id):
    row = get_user(user_id)
    return row["equipped"] if row else ""


def get_accessories(user_id):
    row = get_user(user_id)
    if not row or not row["accessories"]:
        return []
    return [a for a in row["accessories"].split(",") if a]


# ── NPC ──────────────────────────────────────────────────────

def npc_hap(npc_id, npc_name):
    import random
    from config import MIN_POINTS, MAX_POINTS
    points = random.randint(MIN_POINTS, MAX_POINTS)
    with _connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id=?", (npc_id,)).fetchone()
        if not row:
            conn.execute(
                "INSERT INTO users (user_id, username, first_name, points, total_hops, best_score, level, join_date) VALUES (?,?,?,?,?,?,1,?)",
                (npc_id, npc_name, npc_name, points, 1, points, datetime.now().isoformat()),
            )
        else:
            new_total = row["points"] + points
            new_best = max(row["best_score"], points)
            conn.execute(
                "UPDATE users SET points=?, total_hops=total_hops+1, best_score=? WHERE user_id=?",
                (new_total, new_best, npc_id),
            )
    return points


# ── Clan System ──────────────────────────────────────────────

def create_clan(clan_id, name, leader_id):
    with _connect() as conn:
        try:
            conn.execute(
                "INSERT INTO clans (clan_id, name, leader_id, created_at) VALUES (?,?,?,?)",
                (clan_id, name, leader_id, datetime.now().isoformat()),
            )
        except sqlite3.IntegrityError:
            return False
        conn.execute("UPDATE users SET clan_id=? WHERE user_id=?", (clan_id, leader_id))
        return True


def get_clan(clan_id):
    with _connect() as conn:
        return conn.execute("SELECT * FROM clans WHERE clan_id=?", (clan_id,)).fetchone()


def get_clan_by_name(name):
    with _connect() as conn:
        return conn.execute("SELECT * FROM clans WHERE name=?", (name,)).fetchone()


def get_clan_members(clan_id):
    with _connect() as conn:
        return conn.execute("SELECT * FROM users WHERE clan_id=? ORDER BY points DESC", (clan_id,)).fetchall()


def join_clan(user_id, clan_id):
    update_user(user_id, clan_id=clan_id)


def leave_clan(user_id):
    update_user(user_id, clan_id=None)


def get_clan_total_points(clan_id):
    with _connect() as conn:
        return conn.execute("SELECT COALESCE(SUM(points),0) as s FROM users WHERE clan_id=?", (clan_id,)).fetchone()["s"]


def top_clans(limit=10):
    with _connect() as conn:
        return conn.execute("""
            SELECT c.*, COALESCE(SUM(u.points),0) as total_points,
                   COUNT(u.user_id) as member_count
            FROM clans c LEFT JOIN users u ON c.clan_id = u.clan_id
            GROUP BY c.clan_id ORDER BY total_points DESC LIMIT ?
        """, (limit,)).fetchall()


def clan_exists(name):
    with _connect() as conn:
        return conn.execute("SELECT 1 FROM clans WHERE name=?", (name,)).fetchone() is not None


def delete_clan(clan_id):
    with _connect() as conn:
        conn.execute("UPDATE users SET clan_id=NULL WHERE clan_id=?", (clan_id,))
        conn.execute("DELETE FROM clans WHERE clan_id=?", (clan_id,))


# ── Challenge ────────────────────────────────────────────────

def get_challenge():
    with _connect() as conn:
        return conn.execute("SELECT * FROM records WHERE record_type='challenge'").fetchone()


def get_group_total_points():
    with _connect() as conn:
        return conn.execute("SELECT COALESCE(SUM(points),0) as s FROM users WHERE is_banned=0").fetchone()["s"]
