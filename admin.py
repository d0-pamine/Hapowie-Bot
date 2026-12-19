"""
Hapoo Bot - Admin panel.
All admin text-based commands.
"""

import asyncio
from datetime import datetime

import database as db
from config import ADMIN_USER_IDS
from utils import format_points, display_name, format_date, persian_number
from config import LEVEL_NAMES


def is_admin(user_id):
    return user_id in ADMIN_USER_IDS


def _rest(msg, phrase):
    """Return message text after a leading plain-text command phrase."""
    text = (msg.text or "").strip()
    if not text.startswith(phrase):
        return ""
    return text[len(phrase):].strip()


async def cmd_admin_panel(update, ctx):
    """پنل ادمین - Show admin dashboard."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    stats = db.admin_stats()
    top = db.top_users(10)
    lines = [
        "📊 *پنل مدیریت هاپو*",
        "",
        f"👥 تعداد کاربران: *{stats['total_users']}*",
        f"💰 مجموع امتیازات: *{format_points(stats['total_points'])}*",
        f"🐾 تعداد هاپ‌ها: *{format_points(stats['total_hops'])}*",
        f"⚔️ تعداد تیم‌ها: *{stats['total_clans']}*",
        f"🚫 کاربران بن شده: *{stats['banned']}*",
        "",
        "🏆 *۱۰ کاربر برتر:*",
    ]
    for i, row in enumerate(top, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f" {i}."
        name = display_name(row)
        lines.append(f"{medal} {name} — {format_points(row['points'])} ⭐")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_reset_points(update, ctx):
    """ریست امتیاز - Reset all points."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    db.reset_all_points()
    await msg.reply_text("✅ تمام امتیازات کاربران صفر شد! 🔄")


async def cmd_add_points(update, ctx):
    """اضافه امتیاز [user_id] [مقدار] - Add points to a user."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    args = _rest(msg, "اضافه امتیاز").split()
    if len(args) < 2:
        await msg.reply_text(
            "📝 نحوه استفاده:\n"
            "اضافه امتیاز [user_id] [مقدار]"
        )
        return
    try:
        target_id = int(args[0])
        amount = int(args[1])
    except ValueError:
        await msg.reply_text("❌ آیدی کاربر و تعداد امتیاز باید عدد باشند!")
        return
    if amount <= 0:
        await msg.reply_text("❌ تعداد امتیاز باید مثبت باشد!")
        return
    db.get_or_create_user(target_id, None, None, None)
    new_total = db.add_points(target_id, amount)
    await msg.reply_text(
        f"✅ *{format_points(amount)}* امتیاز به کاربر `{target_id}` اضافه شد!\n"
        f"💰 مجموع امتیازات جدید: *{format_points(new_total)}*"
    )


async def cmd_remove_points(update, ctx):
    """کم امتیاز [user_id] [مقدار] - Remove points from a user."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    args = _rest(msg, "کم امتیاز").split()
    if len(args) < 2:
        await msg.reply_text(
            "📝 نحوه استفاده:\n"
            "کم امتیاز [user_id] [مقدار]"
        )
        return
    try:
        target_id = int(args[0])
        amount = int(args[1])
    except ValueError:
        await msg.reply_text("❌ آیدی کاربر و تعداد امتیاز باید عدد باشند!")
        return
    if amount <= 0:
        await msg.reply_text("❌ تعداد امتیاز باید مثبت باشد!")
        return
    new_total = db.remove_points(target_id, amount)
    await msg.reply_text(
        f"✅ *{format_points(amount)}* امتیاز از کاربر `{target_id}` کم شد!\n"
        f"💰 مجموع امتیازات جدید: *{format_points(new_total)}*"
    )


async def cmd_ban_user(update, ctx):
    """بن [user_id] - Ban a user."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    args = _rest(msg, "بن").split()
    if not args:
        await msg.reply_text("📝 نحوه استفاده:\nبن [user_id]")
        return
    try:
        target_id = int(args[0])
    except ValueError:
        await msg.reply_text("❌ آیدی کاربر باید عدد باشد!")
        return
    if target_id in ADMIN_USER_IDS:
        await msg.reply_text("❌ نمی‌تونی ادمین رو بن کنی!")
        return
    db.ban_user(target_id)
    await msg.reply_text(f"🚫 کاربر `{target_id}` بن شد!")


async def cmd_unban_user(update, ctx):
    """آنبن [user_id] - Unban a user."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    args = _rest(msg, "آنبن").split()
    if not args:
        await msg.reply_text("📝 نحوه استفاده:\nآنبن [user_id]")
        return
    try:
        target_id = int(args[0])
    except ValueError:
        await msg.reply_text("❌ آیدی کاربر باید عدد باشد!")
        return
    db.unban_user(target_id)
    await msg.reply_text(f"✅ کاربر `{target_id}` آنبن شد!")


async def cmd_view_user(update, ctx):
    """مشاهده کاربر [user_id] - View user details."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    args = _rest(msg, "مشاهده کاربر").split()
    if not args:
        await msg.reply_text("📝 نحوه استفاده:\nمشاهده کاربر [user_id]")
        return
    try:
        target_id = int(args[0])
    except ValueError:
        await msg.reply_text("❌ آیدی کاربر باید عدد باشد!")
        return
    row = db.get_user(target_id)
    if not row:
        await msg.reply_text("❌ کاربری با این آیدی پیدا نشد!")
        return
    from utils import display_name
    level, hops_in, hops_needed, pct = db.get_hop_progress(row["total_hops"])
    lname, lemoji = LEVEL_NAMES.get(level, ("هاپو", "🐾"))
    rank = db.get_user_rank(target_id)
    lines = [
        f"👤 *اطلاعات کاربر*",
        "",
        f"🆔 آیدی: `{row['user_id']}`",
        f"📛 نام: {row['first_name'] or 'نامشخص'}",
        f"_username: @{row['username'] or 'ندارد'}",
        f"💰 امتیاز: *{format_points(row['points'])}*",
        f"🎯 لول: *{level}* ({lname}) {lemoji}",
        f"🐾 کل هاپ: *{row['total_hops']}*",
        f"🏆 بهترین: *{row['best_score']}*",
        f"⭐ رتبه: *{rank or 'نامشخص'}*",
        f"🔥 استریک: *{row['streak']}*",
        f"📅 تاریخ عضویت: {format_date(row['join_date'])}",
        f"🚫 وضعیت: {'بن شده' if row['is_banned'] else 'فعال'}",
    ]
    if row["clan_id"]:
        clan = db.get_clan(row["clan_id"])
        if clan:
            lines.append(f"⚔️ تیم: {clan['name']}")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_broadcast(update, ctx):
    """پیام همگانی [متن] - Broadcast a message."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    text = _rest(msg, "پیام همگانی")
    if not text:
        await msg.reply_text("📝 نحوه استفاده:\nپیام همگانی [متن]")
        return
    await msg.reply_text(f"✅ در حال ارسال پیام به همه کاربران...")
    sent = 0
    with db._connect() as conn:
        users = conn.execute("SELECT user_id FROM users WHERE is_banned=0").fetchall()
    for u in users:
        try:
            await ctx.bot.send_message(u["user_id"], f"📢 *پیام ادمین:*\n\n{text}", parse_mode="Markdown")
            sent += 1
            await asyncio.sleep(0.1)
        except Exception:
            pass
    await msg.reply_text(f"✅ پیام به *{sent}* کاربر ارسال شد!")


async def cmd_maintenance(update, ctx):
    """حالت تعطیل - Toggle maintenance mode."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    import config
    config.MAINTENANCE_MODE = not getattr(config, "MAINTENANCE_MODE", False)
    state = "فعال ✅" if config.MAINTENANCE_MODE else "غیرفعال ❌"
    await msg.reply_text(f"🔧 حالت تعطیل: {state}")


async def cmd_set_event(update, ctx):
    """تنظیم رویداد [نام] - Set a custom event."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    event_name = _rest(msg, "تنظیم رویداد")
    if not event_name:
        await msg.reply_text("📝 نحوه استفاده:\nتنظیم رویداد [نام رویداد]")
        return
    import config
    config.CUSTOM_EVENT = event_name
    await msg.reply_text(f"✅ رویداد جدید تنظیم شد: *{event_name}*")


async def cmd_view_all_users(update, ctx):
    """مشاهده همه کاربران - View all users."""
    msg = update.message
    if not msg:
        return
    user = msg.from_user
    if not user or not is_admin(user.id):
        await msg.reply_text("⛔ شما دسترسی ادمین ندارید!")
        return
    top = db.top_users(50)
    if not top:
        await msg.reply_text("📊 هنوز کاربری ثبت نشده.")
        return
    lines = ["📋 *لیست همه کاربران:*\n"]
    for i, row in enumerate(top, 1):
        name = display_name(row)
        status = "🚫" if row["is_banned"] else "✅"
        lines.append(f"{i}. {status} {name} (`{row['user_id']}`) — {format_points(row['points'])} ⭐")
    await msg.reply_text("\n".join(lines), parse_mode="Markdown")
