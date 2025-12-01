"""统计数据处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler
from telegram.constants import ParseMode

from ..config import config
from ..database import db
from ..utils import format_stats, create_back_keyboard
from .start import check_admin

async def stats_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示统计数据"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 显示加载中
    await query.edit_message_text("⏳ 正在加载统计数据...")
    
    # 获取统计数据
    stats = await db.get_stats()
    
    # 格式化显示
    text = format_stats(stats)
    
    keyboard = [
        [InlineKeyboardButton("🔄 刷新", callback_data="stats_refresh")],
        [InlineKeyboardButton("🔙 返回", callback_data="main_menu")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def stats_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """刷新统计数据"""
    query = update.callback_query
    await query.answer("正在刷新...")
    
    if not await check_admin(update):
        return
    
    # 获取统计数据
    stats = await db.get_stats()
    
    # 格式化显示
    text = format_stats(stats)
    
    keyboard = [
        [InlineKeyboardButton("🔄 刷新", callback_data="stats_refresh")],
        [InlineKeyboardButton("🔙 返回", callback_data="main_menu")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def register_stats_handlers(application):
    """注册统计处理器"""
    application.add_handler(CallbackQueryHandler(stats_menu, pattern="^stats$"))
    application.add_handler(CallbackQueryHandler(stats_refresh, pattern="^stats_refresh$"))