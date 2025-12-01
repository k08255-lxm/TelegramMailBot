"""帮助处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, CommandHandler
from telegram.constants import ParseMode

from ..utils import format_help, create_back_keyboard
from .start import check_admin

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理 /help 命令"""
    if not await check_admin(update):
        return
    
    text = format_help()
    
    keyboard = [[InlineKeyboardButton("🔙 返回主菜单", callback_data="main_menu")]]
    
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """帮助回调"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    text = format_help()
    
    keyboard = [[InlineKeyboardButton("🔙 返回主菜单", callback_data="main_menu")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def register_help_handlers(application):
    """注册帮助处理器"""
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CallbackQueryHandler(help_callback, pattern="^help$"))