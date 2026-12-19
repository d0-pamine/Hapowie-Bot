"""
Hapoo Bot - Core message handlers with inline buttons.
"""

import random
import asyncio
from datetime import datetime

import database as db
import games
import boosters as boost
import clan
from config import (
    MIN_POINTS, MAX_POINTS, LEADERBOARD_SIZE,
    STREAK_MULTIPLIERS, JACKPOT_POINTS, DAILY_BONUS_MIN, DAILY_BONUS_MAX,
    SHOP_ITEMS, CLAN_CREATE_COST, BOOSTERS, PVP_BET_OPTIONS,
    QUEST_TYPES, QUEST_REWARDS, QUEST_TARGETS,
    CHALLENGE_POINTS, CHALLENGE_REWARD,
)
from utils import (
    random_emoji, display_name, mention_name, format_points,
    format_cooldown, format_date, persian_number,
    make_booster_keyboard, make_confirm_keyboard,
    make_pvp_bet_keyboard, make_pvp_accept_keyboard,
    make_rps_keyboard, make_dice_keyboard, make_darts_keyboard,
    make_post_game_keyboard, make_stats_keyboard,
)

HOP_TEXT = "هاپ هاپ"

# ── In-memory game state for PvP ─────────────────────────────
_pvp_games = {}  # game_id -> {player1, player2, bet, game_type, status, p1_choice, p2_choice}
GAME_NAMES = {"dice": "تاس", "rps": "سنگ-کاغذ-قیچی", "darts": "دارت"}


# ── /start ────────────────────────────────────────────────────

async def cmd_start(update, ctx):
    if not update.effective_chat or update.effective_chat.type == "private":
        return
    msg = update.message
    await msg.reply_text(
        "🐕 *سلاااام! من هاپو هستم، سگ بازیگوش گروه!*\n\n"
        " توی گروه بنویس  *هاپ هاپ*  تا امتیاز بگیری!\n\n"
        "📈 هر چی بیشتر هاپ کنی، لولت بالاتر میره!\n"
        "🎮 بازی PvP، بوستر و کلی چیز دیگه داریم!\n\n"
        "📝 دستورات:\n"
        "  آمار من — مشاهده آمار\n"
        "  بازی‌ها — لیست بازی‌ها\n"
        "  بوسترها — لیست بوسترها",
        parse_mode="Markdown",
    )


# ── هاپ هاپ (Core) ───────────────────────────────────────────

async def handle_hop(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    if not update.effective_chat or update.effective_chat.type == "private":
        return
    if msg.text.strip() != HOP_TEXT:
        return
    user = msg.from_user
    if not user:
        return
    if db.is_banned(user.id):
        await msg.reply_text("🚫 تو بن شدی!")
        return

    db.get_or_create_user(user.id, user.username, user.first_name, user.last_name)

    # Active booster?
    active_booster_name, remaining = db.get_active_booster_remaining(user.id)
    cd_modifier = boost.get_cooldown_modifier(active_booster_name)

    # Cooldown check (active cooldown booster shortens the effective cooldown)
    cooldown_left = db.remaining_cooldown(user.id, cd_modifier)
    if cooldown_left > 0:
        await msg.reply_text(
            f"⏳ وایس {display_name(user)} عزیز! "
            f"هنوز *{format_cooldown(cooldown_left)}* دیگه می‌تونی دوباره هاپ هاپ کنی! 🐶",
            parse_mode="Markdown",
        )
        return

    # Calculate points
    points = random.randint(MIN_POINTS, MAX_POINTS)

    # Streak
    streak = db.get_streak(user.id)
    if db.check_streak(user.id):
        streak += 1
    else:
        streak = 1
    db.set_streak(user.id, streak)

    if streak in STREAK_MULTIPLIERS:
        mult = STREAK_MULTIPLIERS[streak]
        if mult == 0:
            # Jackpot
            db.set_last_hap(user.id)
            db.increment_hops(user.id, JACKPOT_POINTS)
            new_total = db.add_points(user.id, JACKPOT_POINTS)
            await msg.reply_text(
                f"🎰 *جاکپوت!* {display_name(user)} عزیز!\n\n"
                f"🔥 استریک {streak} تایی! *{JACKPOT_POINTS}* امتیاز گرفتی!\n"
                f"💰 مجموع: *{format_points(new_total)}*",
                parse_mode="Markdown",
            )
            return
        else:
            points = int(points * mult)

    # Booster effect
    points = boost.apply_booster_effect(points, active_booster_name)

    # Jackpot chance from booster
    jackpot_extra = boost.get_jackpot_chance(active_booster_name)
    if jackpot_extra > 0 and random.random() < jackpot_extra:
        points *= 3
        await msg.reply_text(f"🔥 بوستر جاکپوت فعال شد! امتیاز ۳ برابر شد!")

    # Midnight bonus
    now = datetime.now()
    if now.hour == 0 and now.minute == 0:
        points *= 10

    db.set_last_hap(user.id)
    db.increment_hops(user.id, points)
    new_total = db.add_points(user.id, points)

    # Level up check
    new_level = db.check_level_up(user.id)
    level_up_msg = ""
    if new_level:
        from config import LEVEL_NAMES
        lname, lemoji = LEVEL_NAMES.get(new_level, ("هاپو", "🐾"))
        if new_level == 50:
            level_up_msg = (
                f"\n\n👑🔥 *لول‌آپ افسانه‌ای!* 🔥👑\n"
                f"{display_name(user)} عزیز به لول ۵۰ رسید!\n"
                f"🎊 تبدیل به **هاپو افسانه** شد!\n"
                f"🏆 ۱۰۰۰ امتیاز جایزه!\n"
            )
            db.add_points(user.id, 1000)
        else:
            level_up_msg = (
                f"\n\n🎉 *لول‌آپ!*\n"
                f"{display_name(user)} عزیز به لول {persian_number(new_level)} رسید! {lemoji}\n"
                f"🐕 نام جدید: {lname}\n"
            )

    # Progress bar
    total_hops = db.get_user(user.id)["total_hops"]
    level, hops_in, hops_needed, pct = db.get_hop_progress(total_hops)
    bar = db.make_progress_bar(pct)
    from config import LEVEL_NAMES
    lname, lemoji = LEVEL_NAMES.get(level, ("هاپو", "🐾"))
    remaining_hops = hops_needed - hops_in

    emoji = random_emoji()
    rank = db.get_user_rank(user.id)

    await msg.reply_text(
        f"{emoji} *هاپ هاپ!* {display_name(user)} عزیز!\n\n"
        f"📊 لول: *{level}* ({lname}) {lemoji}\n"
        f"📈 پیشرفت: *{hops_in}/{hops_needed}* ({pct}%)\n"
        f"[{bar}] {pct}%\n"
        f"🎯 تا لول بعدی: *{remaining_hops}* هاپ دیگه\n\n"
        f"💰 امتیاز: *+{format_points(points)}* | مجموع: *{format_points(new_total)}*\n"
        f"🏆 رتبه: *{rank or '?'}* از *{db.user_count()}* نفر"
        f"{level_up_msg}",
        parse_mode="Markdown",
    )


# ── آمار من ───────────────────────────────────────────────────

async def handle_my_stats(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    row = db.get_user(user.id)
    if not row:
        await msg.reply_text("❌ اول باید هاپ هاپ کنی!")
        return

    level, hops_in, hops_needed, pct = db.get_hop_progress(row["total_hops"])
    bar = db.make_progress_bar(pct)
    from config import LEVEL_NAMES
    lname, lemoji = LEVEL_NAMES.get(level, ("هاپو", "🐾"))
    remaining_hops = hops_needed - hops_in
    cd = db.get_cooldown_for_level(level)
    rank = db.get_user_rank(user.id)
    active_b, b_remaining = db.get_active_booster_remaining(user.id)

    booster_text = ""
    if active_b:
        from boosters import format_booster_status
        booster_text = f"\n\n{format_booster_status(active_b, b_remaining)}"

    text = (
        f"📊 *آمار هاپو* 🐕\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👤 نام: {display_name(user)}\n"
        f"🎯 لول: *{level}* ({lname}) {lemoji}\n\n"
        f"📈 پیشرفت:\n"
        f"[{bar}] {pct}%\n"
        f"🔥 تا لول بعدی: *{remaining_hops}* هاپ دیگه\n"
        f"🎯 کل هاپ\u200cها: *{row['total_hops']}* بار\n"
        f"⚡ کول\u200cداون: *{cd}* ثانیه\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"🏆 رتبه در گروه: *#{rank or '?'}*\n"
        f"⭐ استریک روزانه: *{row['daily_streak']}* روز\n"
        f"{booster_text}"
    )
    await msg.reply_text(text, parse_mode="Markdown", reply_markup=make_stats_keyboard())


# ── لیدربورد لول ─────────────────────────────────────────────

async def handle_level_leaderboard(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    top = db.top_users_by_level(LEADERBOARD_SIZE)
    if not top:
        await msg.reply_text("📊 هنوز کاربری ثبت نشده.")
        return
    lines = ["🏆 *جدول لول برتر*\n"]
    for i, row in enumerate(top, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f" {i}."
        name = display_name(row)
        from config import LEVEL_NAMES
        lname, lemoji = LEVEL_NAMES.get(row["level"], ("هاپو", "🐾"))
        lines.append(f"{medal} {name} — لول {row['level']} {lemoji} ({row['total_hops']} هاپ)")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


# ── بوسترها ───────────────────────────────────────────────────

async def handle_boosters(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    row = db.get_user(user.id)
    if not row:
        await msg.reply_text("❌ اول باید هاپ هاپ کنی!")
        return
    available = boost.get_available_boosters(row["level"])
    if not available:
        await msg.reply_text("❌ هنوز بوستری قابل دسترس نیست. لولت رو بالا ببر!")
        return
    lines = ["⚡ *بوسترها*\n"]
    for name, info in available.items():
        qty = db.get_booster_quantity(user.id, name)
        lines.append(f"{info['emoji']} *{name}* — {format_points(info['price'])} ⭐ | تعداد: {qty}")
    lines.append("\nبرای خرید دکمه زیر رو بزن:")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown", reply_markup=make_booster_keyboard())


async def handle_my_boosters(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    user_boosters = db.get_user_boosters(user.id)
    if not user_boosters:
        await msg.reply_text("📦 بوستری نداری! به بوسترها سر بزن.")
        return
    lines = ["📦 *بوسترهای من:*\n"]
    for b in user_boosters:
        info = BOOSTERS.get(b["booster_name"], {})
        emoji = info.get("emoji", "⚡")
        lines.append(f"{emoji} {b['booster_name']} — تعداد: {b['quantity']}")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


# ── بازی‌ها ───────────────────────────────────────────────────

async def handle_games(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    await msg.reply_text(
        "🎮 *بازی‌ها*\n\n"
        "🎲 بازی تاس — رقابت تاس با حریف\n"
        "🪨 بازی سنگ — سنگ-کاغذ-قیچی\n"
        "🎯 بازی دارت — پرتاب دارت\n\n"
        "📝 برای شروع: به پیام حریف ریپلای کن و بنویس:\n"
        "  بازی تاس\n  بازی سنگ\n  بازی دارت",
        parse_mode="Markdown",
    )


# ── Jitab Callback Handler ───────────────────────────────────

async def callback_handler(update, ctx):
    query = update.callback_query
    if not query:
        return
    await query.answer()
    data = query.data
    user = query.from_user
    if not user:
        return

    # ── Booster purchase flow ──
    if data.startswith("booster_"):
        booster_name = data[len("booster_"):]
        row = db.get_user(user.id)
        if not row:
            await query.edit_message_text("❌ اول باید هاپ هاپ کنی!")
            return
        can, err = boost.can_buy_booster(user.id, booster_name, row["points"], row["level"])
        if not can:
            await query.edit_message_text(err)
            return
        info = BOOSTERS[booster_name]
        await query.edit_message_text(
            f"{info['emoji']} *خرید بوستر: {booster_name}*\n\n"
            f"قیمت: {format_points(info['price'])} ⭐\n"
            f"اثر: {info['effect']}\n"
            f"مدت: {info['duration'] // 60} دقیقه\n\n"
            f"آیا مطمئنی؟",
            parse_mode="Markdown",
            reply_markup=make_confirm_keyboard(booster_name),
        )
        return

    if data.startswith("activate_"):
        booster_name = data[len("activate_"):]
        row = db.get_user(user.id)
        if not row:
            await query.edit_message_text("❌ خطا!")
            return
        can, err = boost.can_buy_booster(user.id, booster_name, row["points"], row["level"])
        if not can:
            await query.edit_message_text(err)
            return
        info = BOOSTERS[booster_name]
        db.remove_points(user.id, info["price"])
        db.buy_booster(user.id, booster_name)
        db.use_booster(user.id, booster_name)
        db.activate_booster(user.id, booster_name, info["duration"])
        await query.edit_message_text(
            f"{info['emoji']} *بوستر فعال شد!*\n\n"
            f"نام: {booster_name}\n"
            f"اثر: {info['effect']}\n"
            f"مدت: {info['duration'] // 60} دقیقه\n\n"
            f"الان هاپ هاپ کن تا اثرش رو ببینی!",
            parse_mode="Markdown",
        )
        return

    if data == "back_boosters":
        await handle_boosters_callback(query, user)
        return

    if data == "back_main":
        await query.edit_message_text("🔙 بازگشت به منوی اصلی.")
        return

    if data == "refresh_stats":
        row = db.get_user(user.id)
        if not row:
            await query.edit_message_text("❌ خطا!")
            return
        level, hops_in, hops_needed, pct = db.get_hop_progress(row["total_hops"])
        bar = db.make_progress_bar(pct)
        from config import LEVEL_NAMES
        lname, lemoji = LEVEL_NAMES.get(level, ("هاپو", "🐾"))
        remaining_hops = hops_needed - hops_in
        cd = db.get_cooldown_for_level(level)
        rank = db.get_user_rank(user.id)
        text = (
            f"📊 *آمار هاپو* 🐕\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"👤 نام: {display_name(user)}\n"
            f"🎯 لول: *{level}* ({lname}) {lemoji}\n\n"
            f"📈 پیشرفت:\n"
            f"[{bar}] {pct}%\n"
            f"🔥 تا لول بعدی: *{remaining_hops}* هاپ دیگه\n"
            f"🎯 کل هاپ\u200cها: *{row['total_hops']}* بار\n"
            f"⚡ کول\u200cداون: *{cd}* ثانیه\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏆 رتبه در گروه: *#{rank or '?'}*\n"
            f"⭐ استریک روزانه: *{row['daily_streak']}* روز"
        )
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=make_stats_keyboard())
        return

    if data == "level_leaderboard":
        await handle_level_leaderboard_callback(query)
        return

    if data.startswith("newgame_"):
        await query.edit_message_text(
            "🔄 برای بازی جدید، روی پیام حریف ریپلای کن و دستور بازی رو بنویس:\n"
            "بازی تاس  /  بازی سنگ  /  بازی دارت",
            parse_mode="Markdown",
        )
        return

    # ── PvP Game Flow ──
    if data.startswith("pvp_accept_"):
        game_id = int(data.split("_")[2])
        if game_id not in _pvp_games:
            await query.edit_message_text("❌ بازی دیگه منقضی شده!")
            return
        game = _pvp_games[game_id]
        if game["status"] != "waiting":
            await query.edit_message_text("❌ بازی قبلاً شروع شده!")
            return
        if game["player2"] != user.id:
            await query.edit_message_text("❌ این دعوت مال تو نیست!")
            return
        # Check balance of both players, then put both stakes into the pot.
        if db.get_points(user.id) < game["bet"]:
            await query.edit_message_text("❌ امتیاز کافی نداری!")
            return
        if db.get_points(game["player1"]) < game["bet"]:
            game["status"] = "rejected"
            await query.edit_message_text("❌ موجودی امتیاز دعوت‌کننده کافی نیست!")
            return
        db.remove_points(game["player1"], game["bet"])
        db.remove_points(game["player2"], game["bet"])
        game["status"] = "active"
        game["p1_choice"] = None
        game["p2_choice"] = None
        # Start game
        p1 = db.get_user(game["player1"])
        p2 = db.get_user(game["player2"])
        game_type = game["game_type"]
        if game_type == "dice":
            kb = make_dice_keyboard(game_id)
        elif game_type == "rps":
            kb = make_rps_keyboard(game_id)
        elif game_type == "darts":
            kb = make_darts_keyboard(game_id)
        else:
            kb = None
        start_text = (
            f"🎮 *بازی {GAME_NAMES.get(game_type, game_type)} شروع شد!*\n\n"
            f"👤 {display_name(p1)} vs 👤 {display_name(p2)}\n"
            f"💰 شرط: {format_points(game['bet'])} ⭐\n\n"
            f"هر کدوم دکمه خودشو بزن!"
        )
        await query.edit_message_text(start_text, parse_mode="Markdown", reply_markup=kb)
        # The invite message lives in player2's chat; send the same keyboard to player1.
        try:
            await ctx.bot.send_message(game["player1"], start_text, parse_mode="Markdown", reply_markup=kb)
        except Exception:
            pass
        return

    if data.startswith("pvp_reject_"):
        game_id = int(data.split("_")[2])
        game = _pvp_games.get(game_id)
        if not game or game["player2"] != user.id or game["status"] != "waiting":
            await query.edit_message_text("❌ این دعوت قابل رد کردن نیست!")
            return
        game["status"] = "rejected"
        await query.edit_message_text("❌ دعوت رد شد!")
        try:
            await ctx.bot.send_message(game["player1"], "❌ حریف دعوت بازی رو رد کرد!")
        except Exception:
            pass
        return

    if data.startswith("dice_"):
        game_id = int(data.split("_")[1])
        if game_id not in _pvp_games:
            await query.edit_message_text("❌ بازی تموم شده!")
            return
        game = _pvp_games[game_id]
        if game["status"] != "active":
            return
        # Record choice
        if user.id == game["player1"]:
            game["p1_choice"] = True
        elif user.id == game["player2"]:
            game["p2_choice"] = True
        # Check if both rolled
        if game["p1_choice"] and game["p2_choice"]:
            s1, s2 = games.play_dice_pvp(game["bet"])
            p1 = db.get_user(game["player1"])
            p2 = db.get_user(game["player2"])
            if s1 > s2:
                winner, loser = game["player1"], game["player2"]
                winner_name, loser_name = display_name(p1), display_name(p2)
                db.add_points(winner, game["bet"] * 2)
            elif s2 > s1:
                winner, loser = game["player2"], game["player1"]
                winner_name, loser_name = display_name(p2), display_name(p1)
                db.add_points(winner, game["bet"] * 2)
            else:
                winner = None
                winner_name = "تساوی"
                db.add_points(game["player1"], game["bet"])
                db.add_points(game["player2"], game["bet"])
            game["status"] = "finished"
            result = (
                f"🎲 *نتیجه تاس*\n\n"
                f"{display_name(p1)}: 🎲 {s1}\n"
                f"{display_name(p2)}: 🎲 {s2}\n\n"
            )
            if winner:
                result += f"🏆 برنده: *{winner_name}*!\n💰 {format_points(game['bet'] * 2)} ⭐"
            else:
                result += f"🤝 تساوی! امتیاز برگشت."
            await query.edit_message_text(result, parse_mode="Markdown", reply_markup=make_post_game_keyboard(game_id))
        else:
            await query.answer("منتظر حریف باش!")
        return

    if data.startswith("rps_"):
        parts = data.split("_")
        game_id = int(parts[1])
        choice = parts[2]
        if game_id not in _pvp_games:
            await query.edit_message_text("❌ بازی تموم شده!")
            return
        game = _pvp_games[game_id]
        if game["status"] != "active":
            return
        if user.id == game["player1"]:
            game["p1_choice"] = choice
        elif user.id == game["player2"]:
            game["p2_choice"] = choice
        if game["p1_choice"] and game["p2_choice"]:
            result = games.play_rps(game["p1_choice"], game["p2_choice"])
            p1 = db.get_user(game["player1"])
            p2 = db.get_user(game["player2"])
            choice_emoji = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}
            if result == "p1":
                db.add_points(game["player1"], game["bet"] * 2)
                winner_name = display_name(p1)
            elif result == "p2":
                db.add_points(game["player2"], game["bet"] * 2)
                winner_name = display_name(p2)
            else:
                winner_name = "تساوی"
                db.add_points(game["player1"], game["bet"])
                db.add_points(game["player2"], game["bet"])
            game["status"] = "finished"
            text = (
                f"🪨 *سنگ-کاغذ-قیچی*\n\n"
                f"{display_name(p1)}: {choice_emoji.get(game['p1_choice'], '?')}\n"
                f"{display_name(p2)}: {choice_emoji.get(game['p2_choice'], '?')}\n\n"
            )
            if result == "tie":
                text += "🤝 تساوی! امتیاز برگشت."
            else:
                text += f"🏆 برنده: *{winner_name}*!\n💰 {format_points(game['bet'] * 2)} ⭐"
            await query.edit_message_text(text, parse_mode="Markdown", reply_markup=make_post_game_keyboard(game_id))
        else:
            await query.answer("منتظر حریف باش!")
        return

    if data.startswith("darts_"):
        game_id = int(data.split("_")[1])
        if game_id not in _pvp_games:
            await query.edit_message_text("❌ بازی تموم شده!")
            return
        game = _pvp_games[game_id]
        if game["status"] != "active":
            return
        if user.id == game["player1"]:
            game["p1_choice"] = games.play_darts()
        elif user.id == game["player2"]:
            game["p2_choice"] = games.play_darts()
        if game["p1_choice"] is not None and game["p2_choice"] is not None:
            s1, s2 = game["p1_choice"], game["p2_choice"]
            p1 = db.get_user(game["player1"])
            p2 = db.get_user(game["player2"])
            if s1 > s2:
                db.add_points(game["player1"], game["bet"] * 2)
                winner_name = display_name(p1)
            elif s2 > s1:
                db.add_points(game["player2"], game["bet"] * 2)
                winner_name = display_name(p2)
            else:
                winner_name = "تساوی"
                db.add_points(game["player1"], game["bet"])
                db.add_points(game["player2"], game["bet"])
            game["status"] = "finished"
            text = (
                f"🎯 *نتیجه دارت*\n\n"
                f"{display_name(p1)}: 🎯 {s1}\n"
                f"{display_name(p2)}: 🎯 {s2}\n\n"
            )
            if winner_name == "تساوی":
                text += "🤝 تساوی! امتیاز برگشت."
            else:
                text += f"🏆 برنده: *{winner_name}*!\n💰 {format_points(game['bet'] * 2)} ⭐"
            await query.edit_message_text(text, parse_mode="Markdown", reply_markup=make_post_game_keyboard(game_id))
        else:
            await query.answer("منتظر حریف باش!")
        return

    await query.edit_message_text("❓ دکمه ناشناخته!")


async def handle_boosters_callback(query, user):
    row = db.get_user(user.id)
    if not row:
        await query.edit_message_text("❌ خطا!")
        return
    available = boost.get_available_boosters(row["level"])
    if not available:
        await query.edit_message_text("❌ بوستری قابل دسترس نیست.")
        return
    lines = ["⚡ *بوسترها*\n"]
    for name, info in available.items():
        qty = db.get_booster_quantity(user.id, name)
        lines.append(f"{info['emoji']} *{name}* — {format_points(info['price'])} ⭐ | تعداد: {qty}")
    await query.edit_message_text("\n".join(lines), parse_mode="Markdown", reply_markup=make_booster_keyboard())


async def handle_level_leaderboard_callback(query):
    top = db.top_users_by_level(LEADERBOARD_SIZE)
    if not top:
        await query.edit_message_text("📊 هنوز کاربری ثبت نشده.")
        return
    lines = ["🏆 *جدول لول برتر*\n"]
    for i, row in enumerate(top, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f" {i}."
        name = display_name(row)
        from config import LEVEL_NAMES
        lname, lemoji = LEVEL_NAMES.get(row["level"], ("هاپو", "🐾"))
        lines.append(f"{medal} {name} — لول {row['level']} {lemoji}")
    await query.edit_message_text("\n".join(lines), parse_mode="Markdown")


# ── PvP game initiation (text-based) ─────────────────────────

async def handle_pvp_start(update, ctx, game_type):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    row = db.get_user(user.id)
    if not row or row["level"] < 2:
        await msg.reply_text("❌ برای بازی PvP حداقل لول ۲ لازمه!")
        return
    # Check if replying to someone
    if not msg.reply_to_message or not msg.reply_to_message.from_user:
        await msg.reply_text("📝 به پیام حریف ریپلای کن!")
        return
    opponent = msg.reply_to_message.from_user
    if opponent.id == user.id:
        await msg.reply_text("❌ نمی‌تونی با خودت بازی کنی!")
        return
    if opponent.is_bot:
        await msg.reply_text("❌ نمی‌تونی با ربات بازی کنی!")
        return
    # Check opponent level
    opp_row = db.get_user(opponent.id)
    if not opp_row or opp_row["level"] < 2:
        await msg.reply_text("❌ حریف حداقل لول ۲ نیست!")
        return
    # Ask for bet
    await msg.reply_text(
        f"🎮 *دعوت به بازی {GAME_NAMES.get(game_type, game_type)}*\n\n"
        f"حریف: {display_name(opponent)}\n"
        f"مبلغ شرط رو انتخاب کن:",
        parse_mode="Markdown",
        reply_markup=make_pvp_bet_keyboard(),
    )
    # Store pending state
    if not hasattr(callback_handler, '_pending_pvp'):
        callback_handler._pending_pvp = {}
    callback_handler._pending_pvp[user.id] = {
        "opponent_id": opponent.id,
        "game_type": game_type,
    }


async def handle_pvp_bet_callback(update, ctx):
    """When user picks a bet amount, create game and invite opponent."""
    query = update.callback_query
    if not query:
        return
    await query.answer()
    data = query.data
    user = query.from_user
    if not user or not data.startswith("bet_"):
        return
    bet = int(data.split("_")[1])
    if bet not in PVP_BET_OPTIONS:
        await query.edit_message_text("❌ مبلغ شرط نامعتبره!")
        return
    pending = getattr(callback_handler, '_pending_pvp', {}).get(user.id)
    if not pending:
        await query.edit_message_text("❌ دعوت منقضی شده!")
        return
    opponent_id = pending["opponent_id"]
    game_type = pending["game_type"]
    # Check balance
    if db.get_points(user.id) < bet:
        await query.edit_message_text("❌ امتیاز کافی نداری!")
        return
    if db.get_points(opponent_id) < bet:
        await query.edit_message_text("❌ حریف امتیاز کافی نداره!")
        return
    # Create game
    game_id = len(_pvp_games) + 1
    _pvp_games[game_id] = {
        "player1": user.id,
        "player2": opponent_id,
        "bet": bet,
        "game_type": game_type,
        "status": "waiting",
        "p1_choice": None,
        "p2_choice": None,
    }
    opponent = db.get_user(opponent_id)
    opp_name = display_name(opponent) if opponent else "ناشناس"
    await query.edit_message_text(
        f"🎮 *دعوت به بازی {GAME_NAMES.get(game_type, game_type)}*\n\n"
        f"👤 {display_name(user)} → 👤 {opp_name}\n"
        f"💰 شرط: {format_points(bet)} ⭐\n\n"
        f"منتظر قبول حریف...",
        parse_mode="Markdown",
    )
    # Send invite to opponent
    try:
        await ctx.bot.send_message(
            opponent_id,
            f"🎮 *دعوت به بازی {GAME_NAMES.get(game_type, game_type)}*\n\n"
            f"👤 {display_name(user)} تو رو به بازی دعوت کرد!\n"
            f"💰 شرط: {format_points(bet)} ⭐\n\n"
            f"قبول می‌کنی؟",
            parse_mode="Markdown",
            reply_markup=make_pvp_accept_keyboard(game_id),
        )
    except Exception:
        await query.edit_message_text("❌ نتونستم به حریف پیام بدم!")
    # Cleanup
    callback_handler._pending_pvp.pop(user.id, None)


# ── فروشگاه / خرید / انتخاب ──────────────────────────────────

async def handle_shop(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    lines = ["🛒 *فروشگاه هاپو*\n"]
    for name, info in SHOP_ITEMS.items():
        lines.append(f"{info['emoji']} *{name}* — {format_points(info['price'])} ⭐")
    lines.append("\n📝 خرید: خرید [نام کالا]")
    lines.append("📝 انتخاب: انتخاب [نام کالا]")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


async def handle_buy(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    text = msg.text.strip()
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        await msg.reply_text("📝 نحوه استفاده:\nخرید [نام کالا]")
        return
    item_name = parts[1].strip()
    if item_name not in SHOP_ITEMS:
        await msg.reply_text("❌ این کالا در فروشگاه موجود نیست!")
        return
    price = SHOP_ITEMS[item_name]["price"]
    if db.get_points(user.id) < price:
        await msg.reply_text(f"❌ امتیاز کافی نداری! {format_points(price)} ⭐ لازمه.")
        return
    result = db.buy_item(user.id, item_name)
    if result == "already_owned":
        await msg.reply_text("❌ این کالا رو قبلاً خریدی!")
        return
    db.remove_points(user.id, price)
    emoji = SHOP_ITEMS[item_name]["emoji"]
    await msg.reply_text(f"🎉 {emoji} *{item_name}* خریداری شد!")


async def handle_equip(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    text = msg.text.strip()
    parts = text.split(maxsplit=1)
    if len(parts) < 2:
        await msg.reply_text("📝 نحوه استفاده:\nانتخاب [نام کالا]")
        return
    item_name = parts[1].strip()
    result = db.equip_item(user.id, item_name)
    if result:
        emoji = SHOP_ITEMS.get(item_name, {}).get("emoji", "")
        await msg.reply_text(f"✅ {emoji} *{item_name}* انتخاب شد!")
    else:
        await msg.reply_text("❌ این کالا رو نداری!")


async def handle_my_accessories(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    accessories = db.get_accessories(user.id)
    equipped = db.get_equipped(user.id)
    if not accessories:
        await msg.reply_text("👗 هنوز اکسسوری نداری!")
        return
    lines = ["👗 *اکسسوری‌های من:*\n"]
    for acc in accessories:
        emoji = SHOP_ITEMS.get(acc, {}).get("emoji", "")
        status = " ✅" if acc == equipped else ""
        lines.append(f"{emoji} {acc}{status}")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


# ── جایزه روزانه ─────────────────────────────────────────────

async def handle_daily(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    db.get_or_create_user(user.id, user.username, user.first_name, user.last_name)
    if not db.can_claim_daily(user.id):
        await msg.reply_text("⏳ جایزه روزانه رو قبلاً گرفتی!")
        return
    bonus = random.randint(DAILY_BONUS_MIN, DAILY_BONUS_MAX)
    streak = db.update_daily_streak(user.id)
    new_total = db.add_points(user.id, bonus)
    extra_msg = ""
    if streak >= 3:
        extra = streak * 10
        db.add_points(user.id, extra)
        new_total += extra
        extra_msg = f"\n🔥 استریک {streak} روزه! +{extra} امتیاز!"
    await msg.reply_text(
        f"🎁 *جایزه روزانه*\n\n"
        f"💰 *{format_points(bonus)}* امتیاز گرفتی! 🐕\n"
        f"📈 مجموع: *{format_points(new_total)}*"
        f"{extra_msg}",
        parse_mode="Markdown",
    )


# ── ساخت/پیوستن/ترک تیم ─────────────────────────────────────

async def handle_clan_create(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    prefix = "ساخت تیم"
    text = msg.text.strip()
    clan_name = text[len(prefix):].strip() if text.startswith(prefix) else ""
    if not clan_name:
        await msg.reply_text("📝 نحوه استفاده:\nساخت تیم [نام تیم]")
        return
    success, message = clan.create_clan(user.id, clan_name)
    await msg.reply_text(message)


async def handle_clan_join(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    prefix = "پیوستن به"
    text = msg.text.strip()
    clan_name = text[len(prefix):].strip() if text.startswith(prefix) else ""
    if not clan_name:
        await msg.reply_text("📝 نحوه استفاده:\nپیوستن به [نام تیم]")
        return
    success, message = clan.join_clan(user.id, clan_name)
    await msg.reply_text(message)


async def handle_clan_info(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    result = clan.clan_info(user.id)
    if isinstance(result, tuple) and len(result) == 2:
        await msg.reply_text(result[1])
        return
    c, members, total_pts = result
    lines = [f"⚔️ *تیم {c['name']}*", "", f"💰 امتیاز کل: *{format_points(total_pts)}*", f"👥 تعداد اعضا: *{len(members)}*", "", "📋 *اعضا:*"]
    for i, m in enumerate(members, 1):
        lines.append(f"  {i}. {display_name(m)} — {format_points(m['points'])} ⭐")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


async def handle_clan_leaderboard(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    top = clan.clan_leaderboard(10)
    if not top:
        await msg.reply_text("⚔️ هنوز تیمی ساخته نشده.")
        return
    lines = ["⚔️ *جدول تیم‌ها*\n"]
    for i, c in enumerate(top, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f" {i}."
        lines.append(f"{medal} {c['name']} — {format_points(c['total_points'])} ⭐ ({c['member_count']} نفر)")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


async def handle_clan_leave(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    success, message = clan.leave_clan(user.id)
    await msg.reply_text(message)


# ── هدیه ─────────────────────────────────────────────────────

async def handle_gift(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    parts = msg.text.strip().split()
    if len(parts) < 4 or parts[1] != "به":
        await msg.reply_text("📝 نحوه استفاده:\nهدیه به [@username] [مقدار]")
        return
    target_username = parts[2].lstrip("@")
    try:
        amount = int(parts[3])
    except ValueError:
        await msg.reply_text("❌ مقدار باید عدد باشه!")
        return
    if not target_username or amount <= 0 or db.get_points(user.id) < amount:
        await msg.reply_text("❌ امتیاز کافی نداری!")
        return
    with db._connect() as conn:
        target = conn.execute("SELECT user_id FROM users WHERE username=?", (target_username,)).fetchone()
    if not target or target["user_id"] == user.id:
        await msg.reply_text("❌ کاربر پیدا نشد  یا نمی‌تونی به خودت بدی!")
        return
    db.remove_points(user.id, amount)
    db.add_points(target["user_id"], amount)
    db.record_gift(user.id, target["user_id"], amount)
    await msg.reply_text(
        f"🎁 *هدیه ارسال شد!*\n{display_name(user)} → @{target_username}\n💰 مقدار: *{format_points(amount)}* ⭐",
        parse_mode="Markdown",
    )


# ── رویداد هفته ──────────────────────────────────────────────

async def handle_weekly_event(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    now = datetime.now()
    import config
    custom = getattr(config, "CUSTOM_EVENT", None)
    if custom:
        await msg.reply_text(f"🎉 *رویداد ویژه:* {custom}")
        return
    weekday = now.weekday()
    if weekday == 4:
        await msg.reply_text("🎉 *جمعه هاپو!* امروز همه امتیازات دو برابره! 🐕")
    elif weekday == 6:
        await msg.reply_text("🎁 *یکشنبه جایزه!* ۳ نفر برتر جایزه ویژه می‌گیرن! 🏆")
    else:
        days = (4 - weekday) % 7
        await msg.reply_text(f"📅 رویداد خاصی فعال نیست.\n🐾 *جمعه هاپو* {days} روز دیگه!", parse_mode="Markdown")


# ── رکوردها ──────────────────────────────────────────────────

async def handle_records(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    records = db.get_all_records()
    if not records:
        await msg.reply_text("🏅 هنوز رکوردی ثبت نشده.")
        return
    names = {"best_score": "🏆 بالاترین امتیاز", "total_hops": "🐾 بیشترین هاپ"}
    lines = ["🏅 *رکوردها*\n"]
    for r in records:
        name = names.get(r["record_type"], r["record_type"])
        lines.append(f"{name}: {r['username']} — {format_points(r['value'])}")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


# ── چالش گروه ────────────────────────────────────────────────

async def handle_challenge(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    challenge = db.get_challenge()
    if not challenge:
        await msg.reply_text("🎯 چالش فعالی وجود نداره!")
        return
    current = db.get_group_total_points()
    target = challenge["value"]
    pct = min(current / target * 100, 100)
    await msg.reply_text(
        f"🎯 *چالش گروه*\n\n💰 فعلی: {format_points(current)} / {format_points(target)}\n📊 {pct:.1f}%",
        parse_mode="Markdown",
    )


# ── ماموریت امروز ────────────────────────────────────────────

async def handle_quest(update, ctx):
    msg = update.message
    if not msg or not msg.text:
        return
    user = msg.from_user
    if not user:
        return
    quest = db.get_quest(user.id)
    if quest:
        progress = quest["progress"]
        claimed = quest["claimed"]
    else:
        progress = 0
        claimed = False
    qtype = hash(str(user.id) + datetime.now().strftime("%Y-%m-%d")) % len(QUEST_TYPES)
    await msg.reply_text(
        f"🎯 *ماموریت امروز*\n\n"
        f"📋 {QUEST_TYPES[qtype]}\n"
        f"🎁 جایزه: *{format_points(QUEST_REWARDS[qtype % len(QUEST_REWARDS)])}* امتیاز\n"
        f"📈 پیشرفت: {progress}/{QUEST_TARGETS[qtype % len(QUEST_TARGETS)]}\n"
        f"{'✅ دریافت شده' if claimed else ''}",
        parse_mode="Markdown",
    )
