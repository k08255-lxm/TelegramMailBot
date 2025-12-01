"""收件箱处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode

from ..config import config
from ..database import db
from ..services.mail_service import mail_service
from ..utils import (
    format_email_card,
    format_email_brief,
    format_email_full,
    format_email_list_item,
    paginate,
    create_pagination_keyboard,
    create_simple_keyboard,
    create_back_keyboard,
    truncate_text
)
from .start import check_admin

async def inbox_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """收件箱菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    keyboard = [
        [InlineKeyboardButton("📊 按重要级查看", callback_data="inbox_by_class")],
        [InlineKeyboardButton("📧 按邮箱查看", callback_data="inbox_by_account")],
        [InlineKeyboardButton("🏷 按标签筛选", callback_data="inbox_by_tag")],
        [InlineKeyboardButton("🔙 返回", callback_data="main_menu")]
    ]
    
    text = """📥 <b>收件箱</b>

请选择查看方式：

• <b>按重要级查看</b> - 分类浏览重要/推销邮件
• <b>按邮箱查看</b> - 按邮箱账户浏览
• <b>按标签筛选</b> - 根据标签筛选邮件"""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def inbox_by_classification(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """按分类查看"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 获取统计
    important_count = await db.count_emails_by_classification('important')
    spam_count = await db.count_emails_by_classification('spam')
    
    keyboard = [
        [InlineKeyboardButton(f"⭐ 重要信息 ({important_count})", callback_data="inbox_class_important_0")],
        [InlineKeyboardButton(f"📢 推销/垃圾 ({spam_count})", callback_data="inbox_class_spam_0")],
        [InlineKeyboardButton("🔙 返回", callback_data="inbox")]
    ]
    
    text = """📊 <b>按重要级查看</b>

选择要查看的分类：

• <b>重要信息</b> - 工作、账单、重要通知等
• <b>推销/垃圾</b> - 广告、营销、订阅推送等"""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def inbox_class_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示分类邮件列表"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 解析回调数据: inbox_class_{classification}_{page}
    parts = query.data.split('_')
    classification = parts[2]  # important 或 spam
    page = int(parts[3]) if len(parts) > 3 else 0
    
    # 获取邮件
    all_emails = await db.get_emails_by_classification(classification, limit=200)
    
    if not all_emails:
        class_name = "重要信息" if classification == "important" else "推销/垃圾"
        text = f"📭 <b>{class_name}</b>\n\n暂无邮件"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="inbox_by_class")]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # 分页
    page_items, total_pages, current_page = paginate(all_emails, page)
    
    # 构建按钮
    buttons = []
    for email_obj in page_items:
        title = format_email_list_item(email_obj)
        buttons.append((title, f"email_detail_{email_obj.id}"))
    
    class_name = "⭐ 重要信息" if classification == "important" else "📢 推销/垃圾"
    text = f"📥 <b>{class_name}</b>\n\n共 {len(all_emails)} 封邮件，第 {current_page + 1}/{total_pages} 页\n\n点击邮件查看详情："
    
    keyboard = create_pagination_keyboard(
        buttons,
        current_page,
        total_pages,
        f"inbox_class_{classification}",
        back_callback="inbox_by_class"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard
    )

async def inbox_by_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """按邮箱查看"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.email_accounts:
        text = "📧 <b>按邮箱查看</b>\n\n暂无邮箱账户，请先添加邮箱。"
        keyboard = [
            [InlineKeyboardButton("➕ 添加邮箱", callback_data="account_add")],
            [InlineKeyboardButton("🔙 返回", callback_data="inbox")]
        ]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # 构建邮箱列表
    keyboard = []
    for account in config.email_accounts:
        count = await db.count_emails_by_account(account.id)
        status = "✅" if account.is_active else "❌"
        keyboard.append([
            InlineKeyboardButton(
                f"{status} {account.email} ({count})",
                callback_data=f"inbox_account_{account.id}_0"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="inbox")])
    
    text = "📧 <b>按邮箱查看</b>\n\n选择要查看的邮箱："
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def inbox_account_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示邮箱邮件列表"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 解析回调数据: inbox_account_{account_id}_{page}
    parts = query.data.split('_')
    account_id = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    
    # 查找账户
    account = None
    for a in config.email_accounts:
        if a.id == account_id:
            account = a
            break
    
    if not account:
        await query.edit_message_text(
            "❌ 邮箱账户不存在",
            reply_markup=create_back_keyboard("inbox_by_account")
        )
        return
    
    # 获取邮件
    all_emails = await db.get_emails_by_account(account_id, limit=200)
    
    if not all_emails:
        text = f"📧 <b>{account.email}</b>\n\n暂无邮件"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="inbox_by_account")]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # 分页
    page_items, total_pages, current_page = paginate(all_emails, page)
    
    # 构建按钮
    buttons = []
    for email_obj in page_items:
        title = format_email_list_item(email_obj)
        buttons.append((title, f"email_detail_{email_obj.id}"))
    
    text = f"📧 <b>{account.email}</b>\n\n共 {len(all_emails)} 封邮件，第 {current_page + 1}/{total_pages} 页\n\n点击邮件查看详情："
    
    keyboard = create_pagination_keyboard(
        buttons,
        current_page,
        total_pages,
        f"inbox_account_{account_id}",
        back_callback="inbox_by_account"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard
    )

async def inbox_by_tag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """按标签筛选"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 获取所有标签
    all_tags = await db.get_all_tags()
    
    if not all_tags:
        text = "🏷 <b>按标签筛选</b>\n\n暂无标签数据"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="inbox")]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # 分页显示标签
    page = 0
    page_items, total_pages, current_page = paginate(all_tags, page)
    
    buttons = []
    for tag, count in page_items:
        buttons.append((f"{tag} ({count})", f"inbox_tag_{tag}_0"))
    
    text = "🏷 <b>按标签筛选</b>\n\n选择标签查看相关邮件："
    
    keyboard = create_pagination_keyboard(
        buttons,
        current_page,
        total_pages,
        "inbox_tags",
        back_callback="inbox"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard
    )

async def inbox_tags_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """标签列表分页"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 解析页码
    parts = query.data.split('_')
    page = int(parts[-1])
    
    all_tags = await db.get_all_tags()
    page_items, total_pages, current_page = paginate(all_tags, page)
    
    buttons = []
    for tag, count in page_items:
        buttons.append((f"{tag} ({count})", f"inbox_tag_{tag}_0"))
    
    text = "🏷 <b>按标签筛选</b>\n\n选择标签查看相关邮件："
    
    keyboard = create_pagination_keyboard(
        buttons,
        current_page,
        total_pages,
        "inbox_tags",
        back_callback="inbox"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard
    )

async def inbox_tag_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示标签邮件列表"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 解析回调数据: inbox_tag_{tag}_{page}
    parts = query.data.split('_')
    tag = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    
    # 获取邮件
    all_emails = await db.get_emails_by_tag(tag, limit=200)
    
    if not all_emails:
        text = f"🏷 <b>{tag}</b>\n\n暂无相关邮件"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="inbox_by_tag")]]
        await query.edit_message_text(
            text,
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    # 分页
    page_items, total_pages, current_page = paginate(all_emails, page)
    
    # 构建按钮
    buttons = []
    for email_obj in page_items:
        title = format_email_list_item(email_obj)
        buttons.append((title, f"email_detail_{email_obj.id}"))
    
    text = f"🏷 <b>{tag}</b>\n\n共 {len(all_emails)} 封邮件，第 {current_page + 1}/{total_pages} 页\n\n点击邮件查看详情："
    
    keyboard = create_pagination_keyboard(
        buttons,
        current_page,
        total_pages,
        f"inbox_tag_{tag}",
        back_callback="inbox_by_tag"
    )
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard
    )

async def email_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """显示邮件详情（精简邮件）"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 解析邮件 ID
    email_id = query.data.replace("email_detail_", "")
    
    email_obj = await db.get_email(email_id)
    
    if not email_obj:
        await query.edit_message_text(
            "❌ 邮件不存在或已删除",
            reply_markup=create_back_keyboard("inbox")
        )
        return
    
    # 标记已读
    await db.mark_email_read(email_id)
    
    # 格式化精简邮件
    text = format_email_card(email_obj)
    
    # 构建按钮
    buttons = [
        [InlineKeyboardButton("📄 查看原文", callback_data=f"view_original_{email_id}")]
    ]
    
    if email_obj.body_translated:
        buttons.append([InlineKeyboardButton("🌐 查看译文", callback_data=f"view_translated_{email_id}")])
    
    buttons.append([InlineKeyboardButton("🔙 返回", callback_data="inbox")])
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def view_original(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看原文"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    email_id = query.data.replace("view_original_", "")
    email_obj = await db.get_email(email_id)
    
    if not email_obj:
        await query.edit_message_text(
            "❌ 邮件不存在",
            reply_markup=create_back_keyboard("inbox")
        )
        return
    
    text = format_email_full(email_obj, show_translated=False)
    
    # 截断过长内容
    if len(text) > 4000:
        text = text[:4000] + "\n\n... (内容过长，已截断)"
    
    buttons = [
        [InlineKeyboardButton("📋 查看精简", callback_data=f"email_detail_{email_id}")]
    ]
    
    if email_obj.body_translated:
        buttons.append([InlineKeyboardButton("🌐 查看译文", callback_data=f"view_translated_{email_id}")])
    
    buttons.append([InlineKeyboardButton("🔙 返回收件箱", callback_data="inbox")])
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def view_translated(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看译文"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    email_id = query.data.replace("view_translated_", "")
    email_obj = await db.get_email(email_id)
    
    if not email_obj:
        await query.edit_message_text(
            "❌ 邮件不存在",
            reply_markup=create_back_keyboard("inbox")
        )
        return
    
    if not email_obj.body_translated:
        await query.answer("该邮件没有译文", show_alert=True)
        return
    
    text = format_email_full(email_obj, show_translated=True)
    
    # 截断过长内容
    if len(text) > 4000:
        text = text[:4000] + "\n\n... (内容过长，已截断)"
    
    buttons = [
        [InlineKeyboardButton("📋 查看精简", callback_data=f"email_detail_{email_id}")],
        [InlineKeyboardButton("📄 查看原文", callback_data=f"view_original_{email_id}")],
        [InlineKeyboardButton("🔙 返回收件箱", callback_data="inbox")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

async def view_detail_spam(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看垃圾邮件详情"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    email_id = query.data.replace("view_detail_", "")
    email_obj = await db.get_email(email_id)
    
    if not email_obj:
        await query.edit_message_text(
            "❌ 邮件不存在",
            reply_markup=create_back_keyboard("inbox")
        )
        return
    
    # 显示精简邮件
    text = format_email_card(email_obj)
    
    buttons = [
        [InlineKeyboardButton("📄 查看原文", callback_data=f"view_original_{email_id}")]
    ]
    
    if email_obj.body_translated:
        buttons.append([InlineKeyboardButton("🌐 查看译文", callback_data=f"view_translated_{email_id}")])
    
    buttons.append([InlineKeyboardButton("🔙 返回", callback_data="inbox")])
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(buttons)
    )

def register_inbox_handlers(application):
    """注册收件箱处理器"""
    application.add_handler(CallbackQueryHandler(inbox_menu, pattern="^inbox$"))
    application.add_handler(CallbackQueryHandler(inbox_by_classification, pattern="^inbox_by_class$"))
    application.add_handler(CallbackQueryHandler(inbox_class_list, pattern=r"^inbox_class_(important|spam)_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_class_list, pattern=r"^inbox_class_(important|spam)_page_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_by_account, pattern="^inbox_by_account$"))
    application.add_handler(CallbackQueryHandler(inbox_account_list, pattern=r"^inbox_account_[^_]+_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_account_list, pattern=r"^inbox_account_[^_]+_page_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_by_tag, pattern="^inbox_by_tag$"))
    application.add_handler(CallbackQueryHandler(inbox_tags_page, pattern=r"^inbox_tags_page_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_tag_list, pattern=r"^inbox_tag_[^_]+_\d+$"))
    application.add_handler(CallbackQueryHandler(inbox_tag_list, pattern=r"^inbox_tag_[^_]+_page_\d+$"))
    application.add_handler(CallbackQueryHandler(email_detail, pattern=r"^email_detail_"))
    application.add_handler(CallbackQueryHandler(view_original, pattern=r"^view_original_"))
    application.add_handler(CallbackQueryHandler(view_translated, pattern=r"^view_translated_"))
    application.add_handler(CallbackQueryHandler(view_detail_spam, pattern=r"^view_detail_"))