"""启动和主菜单处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ContextTypes, 
    CommandHandler, 
    CallbackQueryHandler
)
from telegram.constants import ParseMode

from ..config import config
from ..database import db
from ..utils import create_simple_keyboard

async def check_admin(update: Update) -> bool:
    """检查是否为管理员"""
    user_id = update.effective_user.id
    if not config.is_admin(user_id):
        text = "⛔ 抱歉，您没有权限使用此 Bot。\n\n如需使用，请联系管理员添加您的用户 ID。"
        if update.callback_query:
            await update.callback_query.answer("无权限", show_alert=True)
        else:
            await update.message.reply_text(text)
        return False
    return True

def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """获取主菜单键盘"""
    keyboard = [
        [InlineKeyboardButton("📥 查看收件箱", callback_data="inbox")],
        [InlineKeyboardButton("✉️ 发件", callback_data="compose")],
        [InlineKeyboardButton("📧 管理账户", callback_data="accounts")],
        [InlineKeyboardButton("📊 查看统计数据", callback_data="stats")],
        [InlineKeyboardButton("⚙️ 设置", callback_data="settings")],
        [InlineKeyboardButton("❓ 帮助", callback_data="help")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_main_menu_text() -> str:
    """获取主菜单文本"""
    return """📬 <b>Telegram 邮件 Bot</b>

欢迎使用邮件管理机器人！

请选择操作：

• <b>查看收件箱</b> - 浏览已收取的邮件
• <b>发件</b> - 撰写并发送新邮件
• <b>管理账户</b> - 添加/删除邮箱账户
• <b>查看统计</b> - 查看运行数据
• <b>设置</b> - 配置 Bot 参数
• <b>帮助</b> - 查看使用说明"""

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理 /start 命令"""
    if not await check_admin(update):
        return
    
    # 清除用户状态
    await db.clear_user_state(update.effective_user.id)
    
    await update.message.reply_text(
        get_main_menu_text(),
        parse_mode=ParseMode.HTML,
        reply_markup=get_main_menu_keyboard()
    )

async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理 /menu 命令"""
    if not await check_admin(update):
        return
    
    # 清除用户状态
    await db.clear_user_state(update.effective_user.id)
    
    await update.message.reply_text(
        get_main_menu_text(),
        parse_mode=ParseMode.HTML,
        reply_markup=get_main_menu_keyboard()
    )

async def back_to_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """返回主菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 清除用户状态
    await db.clear_user_state(update.effective_user.id)
    
    await query.edit_message_text(
        get_main_menu_text(),
        parse_mode=ParseMode.HTML,
        reply_markup=get_main_menu_keyboard()
    )

async def noop_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """空操作回调（用于分页指示器等）"""
    await update.callback_query.answer()

def register_start_handlers(application):
    """注册启动相关处理器"""
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("menu", menu_command))
    application.add_handler(CallbackQueryHandler(back_to_main_menu, pattern="^main_menu$"))
    application.add_handler(CallbackQueryHandler(back_to_main_menu, pattern="^back$"))
    application.add_handler(CallbackQueryHandler(noop_callback, pattern="^noop$"))