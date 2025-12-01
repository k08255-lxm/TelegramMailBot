"""设置处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode
from datetime import datetime
import uuid

from ..config import config, AIModel, BlackWhiteListItem, Prompts
from ..database import db
from ..services.ai_service import ai_service
from ..utils import (
    validate_url,
    validate_telegram_id,
    validate_positive_int,
    create_back_keyboard,
    escape_html,
    format_ai_model_info,
    format_blackwhite_list_item,
    paginate,
    create_pagination_keyboard
)
from .start import check_admin

# 设置状态
STATE_AI_ADD_URL = "ai_add_url"
STATE_AI_ADD_TOKEN = "ai_add_token"
STATE_AI_ADD_MODEL = "ai_add_model"
STATE_AI_ADD_NAME = "ai_add_name"
STATE_AI_SCAN_SELECT = "ai_scan_select"
STATE_PROMPT_EDIT = "prompt_edit"
STATE_ADMIN_ADD = "admin_add"
STATE_BLACKLIST_ADD_PATTERN = "blacklist_add_pattern"
STATE_BLACKLIST_ADD_REASON = "blacklist_add_reason"
STATE_WHITELIST_ADD_PATTERN = "whitelist_add_pattern"
STATE_WHITELIST_ADD_REASON = "whitelist_add_reason"
STATE_SET_PAGE_SIZE = "set_page_size"
STATE_SET_POLL_INTERVAL = "set_poll_interval"
STATE_SET_MAX_TAGS = "set_max_tags"
STATE_SET_MAX_SUMMARY = "set_max_summary"

# ==================== Bot 设置 ====================

async def settings_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Bot 设置菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    keyboard = [
        [InlineKeyboardButton(f"📄 翻页设置 (当前: {config.page_size})", callback_data="settings_page_size")],
        [InlineKeyboardButton(f"⏱ 轮询时间 (当前: {config.poll_interval_minutes}分钟)", callback_data="settings_poll_interval")],
        [InlineKeyboardButton(f"👥 管理员设置 ({len(config.admin_ids)}人)", callback_data="settings_admins")],
        [InlineKeyboardButton("🔙 返回", callback_data="settings")]
    ]
    
    text = """⚙️ <b>Bot 设置</b>

请选择设置项："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_page_size(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """翻页设置"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_SET_PAGE_SIZE, {})
    
    text = f"""📄 <b>翻页设置</b>

当前值：{config.page_size}

请输入新的每页显示数量（1-20）："""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="settings_bot")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_poll_interval(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """轮询时间设置"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_SET_POLL_INTERVAL, {})
    
    text = f"""⏱ <b>轮询时间设置</b>

当前值：{config.poll_interval_minutes} 分钟

请输入新的轮询间隔（1-60分钟）："""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="settings_bot")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_admins(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """管理员设置"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    keyboard = [
        [InlineKeyboardButton("➕ 添加管理员", callback_data="admin_add")],
        [InlineKeyboardButton("📋 查看管理员", callback_data="admin_list")],
        [InlineKeyboardButton("🔙 返回", callback_data="settings_bot")]
    ]
    
    text = f"""👥 <b>管理员设置</b>

当前管理员数量：{len(config.admin_ids)}

请选择操作："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """添加管理员"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_ADMIN_ADD, {})
    
    text = """➕ <b>添加管理员</b>

请输入要添加的 Telegram 用户 ID：

<i>用户可以通过 @userinfobot 获取自己的 ID</i>"""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="settings_admins")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看管理员列表"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.admin_ids:
        text = "👥 暂无管理员"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="settings_admins")]]
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for admin_id in config.admin_ids:
        keyboard.append([
            InlineKeyboardButton(
                f"👤 {admin_id}",
                callback_data=f"admin_detail_{admin_id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="settings_admins")])
    
    text = "👥 <b>管理员列表</b>\n\n选择管理员进行操作："
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """管理员详情"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    admin_id = int(query.data.replace("admin_detail_", ""))
    
    if admin_id not in config.admin_ids:
        await query.edit_message_text(
            "❌ 管理员不存在",
            reply_markup=create_back_keyboard("admin_list")
        )
        return
    
    # 检查是否是当前用户
    is_self = admin_id == update.effective_user.id
    
    text = f"""👤 <b>管理员详情</b>

用户 ID：<code>{admin_id}</code>"""
    
    if is_self:
        text += "\n\n<i>这是您自己的账户</i>"
    
    keyboard = []
    
    # 不能删除自己，且至少保留一个管理员
    if not is_self and len(config.admin_ids) > 1:
        keyboard.append([InlineKeyboardButton("🗑 删除", callback_data=f"admin_del_confirm_{admin_id}")])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="admin_list")])
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_del_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """确认删除管理员"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    admin_id = int(query.data.replace("admin_del_confirm_", ""))
    
    text = f"""⚠️ <b>确认删除</b>

确定要删除管理员 <code>{admin_id}</code> 吗？

删除后该用户将无法使用 Bot。"""
    
    keyboard = [
        [
            InlineKeyboardButton("✅ 确认删除", callback_data=f"admin_del_do_{admin_id}"),
            InlineKeyboardButton("❌ 取消", callback_data=f"admin_detail_{admin_id}")
        ]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def admin_del_do(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """执行删除管理员"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    admin_id = int(query.data.replace("admin_del_do_", ""))
    
    if admin_id in config.admin_ids:
        config.admin_ids.remove(admin_id)
        config.save()
        text = f"✅ 管理员 {admin_id} 已删除"
    else:
        text = "❌ 管理员不存在"
    
    await query.edit_message_text(
        text,
        reply_markup=create_back_keyboard("admin_list")
    )

# ==================== 黑白名单设置 ====================

async def settings_bwlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """黑白名单设置菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    keyboard = [
        [InlineKeyboardButton(f"🚫 黑名单 ({len(config.blacklist)})", callback_data="bwlist_black")],
        [InlineKeyboardButton(f"✅ 白名单 ({len(config.whitelist)})", callback_data="bwlist_white")],
        [InlineKeyboardButton("🔙 返回", callback_data="settings")]
    ]
    
    text = """📝 <b>黑白名单设置</b>

• <b>黑名单</b> - 来自指定邮箱/域的邮件直接归类为 spam
• <b>白名单</b> - 来自指定邮箱/域的邮件直接归类为重要

请选择："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def bwlist_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """黑/白名单菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    list_type = query.data.replace("bwlist_", "")  # black 或 white
    
    if list_type == "black":
        items = config.blacklist
        title = "🚫 黑名单"
        add_callback = "blacklist_add"
        view_callback = "blacklist_view"
    else:
        items = config.whitelist
        title = "✅ 白名单"
        add_callback = "whitelist_add"
        view_callback = "whitelist_view"
    
    keyboard = [
        [InlineKeyboardButton("➕ 添加", callback_data=add_callback)],
        [InlineKeyboardButton("📋 查看列表", callback_data=view_callback)],
        [InlineKeyboardButton("🔙 返回", callback_data="settings_bwlist")]
    ]
    
    text = f"""{title}

当前条目数：{len(items)}

请选择操作："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def blacklist_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """添加黑名单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_BLACKLIST_ADD_PATTERN, {})
    
    text = """🚫 <b>添加黑名单</b>

请输入要屏蔽的邮箱地址或域名：

<i>例如：spam@example.com 或 example.com</i>"""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="bwlist_black")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def whitelist_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """添加白名单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_WHITELIST_ADD_PATTERN, {})
    
    text = """✅ <b>添加白名单</b>

请输入要信任的邮箱地址或域名：

<i>例如：boss@company.com 或 company.com</i>"""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="bwlist_white")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def blacklist_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看黑名单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.blacklist:
        text = "🚫 黑名单为空"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="bwlist_black")]]
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for item in config.blacklist:
        keyboard.append([
            InlineKeyboardButton(
                f"🚫 {item.pattern}",
                callback_data=f"blacklist_detail_{item.id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="bwlist_black")])
    
    text = "🚫 <b>黑名单</b>\n\n选择条目查看详情："
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def whitelist_view(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看白名单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.whitelist:
        text = "✅ 白名单为空"
        keyboard = [[InlineKeyboardButton("🔙 返回", callback_data="bwlist_white")]]
        await query.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = []
    for item in config.whitelist:
        keyboard.append([
            InlineKeyboardButton(
                f"✅ {item.pattern}",
                callback_data=f"whitelist_detail_{item.id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="bwlist_white")])
    
    text = "✅ <b>白名单</b>\n\n选择条目查看详情："
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def blacklist_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """黑名单详情"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    item_id = query.data.replace("blacklist_detail_", "")
    
    item = None
    for i in config.blacklist:
        if i.id == item_id:
            item = i
            break
    
    if not item:
        await query.edit_message_text(
            "❌ 条目不存在",
            reply_markup=create_back_keyboard("blacklist_view")
        )
        return
    
    text = format_blackwhite_list_item(item)
    
    keyboard = [
        [InlineKeyboardButton("🗑 移除", callback_data=f"blacklist_del_{item_id}")],
        [InlineKeyboardButton("🔙 返回", callback_data="blacklist_view")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def whitelist_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """白名单详情"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    item_id = query.data.replace("whitelist_detail_", "")
    
    item = None
    for i in config.whitelist:
        if i.id == item_id:
            item = i
            break
    
    if not item:
        await query.edit_message_text(
            "❌ 条目不存在",
            reply_markup=create_back_keyboard("whitelist_view")
        )
        return
    
    text = format_blackwhite_list_item(item)
    
    keyboard = [
        [InlineKeyboardButton("🗑 移除", callback_data=f"whitelist_del_{item_id}")],
        [InlineKeyboardButton("🔙 返回", callback_data="whitelist_view")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def blacklist_del(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """删除黑名单条目"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    item_id = query.data.replace("blacklist_del_", "")
    
    for i, item in enumerate(config.blacklist):
        if item.id == item_id:
            config.blacklist.pop(i)
            config.save()
            break
    
    await query.edit_message_text(
        "✅ 已从黑名单移除",
        reply_markup=create_back_keyboard("blacklist_view")
    )

async def whitelist_del(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """删除白名单条目"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    item_id = query.data.replace("whitelist_del_", "")
    
    for i, item in enumerate(config.whitelist):
        if item.id == item_id:
            config.whitelist.pop(i)
            config.save()
            break
    
    await query.edit_message_text(
        "✅ 已从白名单移除",
        reply_markup=create_back_keyboard("whitelist_view")
    )

# ==================== 其他设置 ====================

async def settings_other(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """其他设置菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    keyboard = [
        [InlineKeyboardButton("📋 查看日志", callback_data="settings_logs")],
        [InlineKeyboardButton("🗑 清理缓存", callback_data="settings_clear_cache")],
        [InlineKeyboardButton(f"🏷 标签数量上限 ({config.max_tags_per_mail})", callback_data="settings_max_tags")],
        [InlineKeyboardButton(f"📝 摘要长度上限 ({config.max_summary_length})", callback_data="settings_max_summary")],
        [InlineKeyboardButton("🔙 返回", callback_data="settings")]
    ]
    
    text = """🔧 <b>其他设置</b>

请选择设置项："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看日志"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    logs = await db.get_logs(50)
    
    if not logs:
        text = "📋 暂无日志"
    else:
        log_text = "".join(logs[-30:])  # 最后30行
        if len(log_text) > 3500:
            log_text = log_text[-3500:]
        text = f"📋 <b>最近日志</b>\n\n<code>{escape_html(log_text)}</code>"
    
    keyboard = [
        [InlineKeyboardButton("🔄 刷新", callback_data="settings_logs")],
        [InlineKeyboardButton("🔙 返回", callback_data="settings_other")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_clear_cache(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """清理缓存"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.clear_cache()
    
    await query.edit_message_text(
        "✅ 缓存已清理",
        reply_markup=create_back_keyboard("settings_other")
    )

async def settings_max_tags(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """设置标签数量上限"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_SET_MAX_TAGS, {})
    
    text = f"""🏷 <b>标签数量上限</b>

当前值：{config.max_tags_per_mail}

请输入新的标签数量上限（1-10）："""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="settings_other")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def settings_max_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """设置摘要长度上限"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.set_user_state(update.effective_user.id, STATE_SET_MAX_SUMMARY, {})
    
    text = f"""📝 <b>摘要长度上限</b>

当前值：{config.max_summary_length}

请输入新的摘要长度上限（50-500）："""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="settings_other")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ==================== 输入处理 ====================

async def handle_settings_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理设置输入"""
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        return
    
    state = state_data['state']
    data = state_data['data']
    text = update.message.text.strip()
    
    # AI 模型添加流程
    if state == STATE_AI_ADD_URL:
        valid, error = validate_url(text)
        if not valid:
            await update.message.reply_text(
                f"❌ {error}\n\n请重新输入 API Base URL：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
                ])
            )
            return
        
        data['base_url'] = text
        await db.set_user_state(user_id, STATE_AI_ADD_TOKEN, data)
        
        await update.message.reply_text(
            "请输入 API Token：",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
            ])
        )
    
    elif state == STATE_AI_ADD_TOKEN:
        data['api_key'] = text
        await db.set_user_state(user_id, STATE_AI_ADD_MODEL, data)
        
        # 尝试扫描模型
        await update.message.reply_text("⏳ 正在尝试获取可用模型列表...")
        
        success, models = await ai_service.scan_models(data['base_url'], text)
        
        if success and models:
            data['available_models'] = models
            await db.set_user_state(user_id, STATE_AI_SCAN_SELECT, data)
            
            keyboard = []
            for model in models[:10]:  # 最多显示10个
                keyboard.append([
                    InlineKeyboardButton(model, callback_data=f"ai_select_model_{model}")
                ])
            keyboard.append([InlineKeyboardButton("✏️ 手动输入", callback_data="ai_model_manual")])
            keyboard.append([InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")])
            
            await update.message.reply_text(
                "找到以下可用模型，请选择：",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        else:
            await update.message.reply_text(
                "未能自动获取模型列表，请手动输入模型名称：\n\n"
                "<i>例如：gpt-3.5-turbo、gpt-4、claude-3-sonnet 等</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
                ])
            )
    
    elif state == STATE_AI_ADD_MODEL:
        data['model_name'] = text
        await db.set_user_state(user_id, STATE_AI_ADD_NAME, data)
        
        await update.message.reply_text(
            "请输入模型备注名（用于显示）：\n\n"
            f"<i>例如：GPT-4、Claude 等</i>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
            ])
        )
    
    elif state == STATE_AI_ADD_NAME:
        # 创建模型
        model = AIModel(
            id=str(uuid.uuid4()),
            name=text,
            base_url=data['base_url'],
            api_key=data['api_key'],
            model_name=data['model_name'],
            is_default=len(config.ai_models) == 0  # 第一个模型设为默认
        )
        
        # 测试连接
        await update.message.reply_text("⏳ 正在测试模型连接...")
        
        success, message = await ai_service.check_model(model)
        
        await db.clear_user_state(user_id)
        
        if success:
            config.ai_models.append(model)
            config.save()
            
            await update.message.reply_text(
                f"✅ <b>模型添加成功</b>\n\n"
                f"🤖 <b>名称：</b>{escape_html(text)}\n"
                f"🌐 <b>Base URL：</b>{escape_html(data['base_url'])}\n"
                f"🔧 <b>模型：</b>{escape_html(data['model_name'])}",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ 继续添加", callback_data="ai_model_add")],
                    [InlineKeyboardButton("🔙 返回", callback_data="settings_ai_api")]
                ])
            )
        else:
            await update.message.reply_text(
                f"❌ <b>模型连接测试失败</b>\n\n"
                f"错误：{escape_html(message)}\n\n"
                f"模型未添加，请检查配置后重试。",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 重试", callback_data="ai_model_add")],
                    [InlineKeyboardButton("🔙 返回", callback_data="settings_ai_api")]
                ])
            )
    
    # Prompt 编辑
    elif state == STATE_PROMPT_EDIT:
        prompt_type = data.get('prompt_type')
        
        if prompt_type == "classification":
            config.prompts.classification = text
        elif prompt_type == "summary":
            config.prompts.summary = text
        elif prompt_type == "translation":
            config.prompts.translation = text
        elif prompt_type == "title_translation":
            config.prompts.title_translation = text
        elif prompt_type == "auto_tags":
            config.prompts.auto_tags = text
        
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            "✅ Prompt 已更新",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 返回", callback_data=f"prompt_view_{prompt_type}")]
            ])
        )
    
    # 添加管理员
    elif state == STATE_ADMIN_ADD:
        valid, admin_id, error = validate_telegram_id(text)
        if not valid:
            await update.message.reply_text(
                f"❌ {error}\n\n请重新输入用户 ID：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_admins")]
                ])
            )
            return
        
        if admin_id in config.admin_ids:
            await update.message.reply_text(
                "❌ 该用户已是管理员",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔙 返回", callback_data="settings_admins")]
                ])
            )
            return
        
        config.admin_ids.append(admin_id)
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 已添加管理员：{admin_id}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ 继续添加", callback_data="admin_add")],
                [InlineKeyboardButton("🔙 返回", callback_data="settings_admins")]
            ])
        )
    
    # 黑名单添加
    elif state == STATE_BLACKLIST_ADD_PATTERN:
        data['pattern'] = text.lower().strip()
        await db.set_user_state(user_id, STATE_BLACKLIST_ADD_REASON, data)
        
        await update.message.reply_text(
            f"📝 规则：<code>{escape_html(text)}</code>\n\n"
            "请输入添加原因（可选，直接发送 - 跳过）：",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ 跳过", callback_data="blacklist_skip_reason")],
                [InlineKeyboardButton("❌ 取消", callback_data="bwlist_black")]
            ])
        )
    
    elif state == STATE_BLACKLIST_ADD_REASON:
        reason = text if text != "-" else ""
        
        item = BlackWhiteListItem(
            id=str(uuid.uuid4()),
            type='black',
            pattern=data['pattern'],
            reason=reason,
            added_time=datetime.now().isoformat()
        )
        
        config.blacklist.append(item)
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 已添加到黑名单：{escape_html(data['pattern'])}",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ 继续添加", callback_data="blacklist_add")],
                [InlineKeyboardButton("🔙 返回", callback_data="bwlist_black")]
            ])
        )
    
    # 白名单添加
    elif state == STATE_WHITELIST_ADD_PATTERN:
        data['pattern'] = text.lower().strip()
        await db.set_user_state(user_id, STATE_WHITELIST_ADD_REASON, data)
        
        await update.message.reply_text(
            f"📝 规则：<code>{escape_html(text)}</code>\n\n"
            "请输入添加原因（可选，直接发送 - 跳过）：",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⏭ 跳过", callback_data="whitelist_skip_reason")],
                [InlineKeyboardButton("❌ 取消", callback_data="bwlist_white")]
            ])
        )
    
    elif state == STATE_WHITELIST_ADD_REASON:
        reason = text if text != "-" else ""
        
        item = BlackWhiteListItem(
            id=str(uuid.uuid4()),
            type='white',
            pattern=data['pattern'],
            reason=reason,
            added_time=datetime.now().isoformat()
        )
        
        config.whitelist.append(item)
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 已添加到白名单：{escape_html(data['pattern'])}",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("➕ 继续添加", callback_data="whitelist_add")],
                [InlineKeyboardButton("🔙 返回", callback_data="bwlist_white")]
            ])
        )
    
    # 翻页设置
    elif state == STATE_SET_PAGE_SIZE:
        valid, value, error = validate_positive_int(text, "每页数量")
        if not valid or value < 1 or value > 20:
            await update.message.reply_text(
                "❌ 请输入 1-20 之间的数字：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_bot")]
                ])
            )
            return
        
        config.page_size = value
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 每页显示数量已设置为：{value}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 返回", callback_data="settings_bot")]
            ])
        )
    
    # 轮询间隔设置
    elif state == STATE_SET_POLL_INTERVAL:
        valid, value, error = validate_positive_int(text, "轮询间隔")
        if not valid or value < 1 or value > 60:
            await update.message.reply_text(
                "❌ 请输入 1-60 之间的数字（分钟）：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_bot")]
                ])
            )
            return
        
        config.poll_interval_minutes = value
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 轮询间隔已设置为：{value} 分钟",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 返回", callback_data="settings_bot")]
            ])
        )
    
    # 标签数量上限
    elif state == STATE_SET_MAX_TAGS:
        valid, value, error = validate_positive_int(text, "标签数量")
        if not valid or value < 1 or value > 10:
            await update.message.reply_text(
                "❌ 请输入 1-10 之间的数字：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_other")]
                ])
            )
            return
        
        config.max_tags_per_mail = value
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 标签数量上限已设置为：{value}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 返回", callback_data="settings_other")]
            ])
        )
    
    # 摘要长度上限
    elif state == STATE_SET_MAX_SUMMARY:
        valid, value, error = validate_positive_int(text, "摘要长度")
        if not valid or value < 50 or value > 500:
            await update.message.reply_text(
                "❌ 请输入 50-500 之间的数字：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="settings_other")]
                ])
            )
            return
        
        config.max_summary_length = value
        config.save()
        await db.clear_user_state(user_id)
        
        await update.message.reply_text(
            f"✅ 摘要长度上限已设置为：{value}",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔙 返回", callback_data="settings_other")]
            ])
        )

# ==================== 额外回调处理 ====================

async def ai_select_model(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """从扫描结果选择模型"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    model_name = query.data.replace("ai_select_model_", "")
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期，请重新操作",
            reply_markup=create_back_keyboard("settings_ai_api")
        )
        return
    
    data = state_data['data']
    data['model_name'] = model_name
    await db.set_user_state(user_id, STATE_AI_ADD_NAME, data)
    
    await query.edit_message_text(
        f"已选择模型：<code>{escape_html(model_name)}</code>\n\n"
        "请输入模型备注名（用于显示）：",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
        ])
    )

async def ai_model_manual(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """手动输入模型名"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期，请重新操作",
            reply_markup=create_back_keyboard("settings_ai_api")
        )
        return
    
    data = state_data['data']
    await db.set_user_state(user_id, STATE_AI_ADD_MODEL, data)
    
    await query.edit_message_text(
        "请手动输入模型名称：\n\n"
        "<i>例如：gpt-3.5-turbo、gpt-4、claude-3-sonnet 等</i>",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("❌ 取消", callback_data="settings_ai_api")]
        ])
    )

async def blacklist_skip_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """跳过黑名单原因"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期",
            reply_markup=create_back_keyboard("bwlist_black")
        )
        return
    
    data = state_data['data']
    
    item = BlackWhiteListItem(
        id=str(uuid.uuid4()),
        type='black',
        pattern=data['pattern'],
        reason="",
        added_time=datetime.now().isoformat()
    )
    
    config.blacklist.append(item)
    config.save()
    await db.clear_user_state(user_id)
    
    await query.edit_message_text(
        f"✅ 已添加到黑名单：{escape_html(data['pattern'])}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ 继续添加", callback_data="blacklist_add")],
            [InlineKeyboardButton("🔙 返回", callback_data="bwlist_black")]
        ])
    )

async def whitelist_skip_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """跳过白名单原因"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期",
            reply_markup=create_back_keyboard("bwlist_white")
        )
        return
    
    data = state_data['data']
    
    item = BlackWhiteListItem(
        id=str(uuid.uuid4()),
        type='white',
        pattern=data['pattern'],
        reason="",
        added_time=datetime.now().isoformat()
    )
    
    config.whitelist.append(item)
    config.save()
    await db.clear_user_state(user_id)
    
    await query.edit_message_text(
        f"✅ 已添加到白名单：{escape_html(data['pattern'])}",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("➕ 继续添加", callback_data="whitelist_add")],
            [InlineKeyboardButton("🔙 返回", callback_data="bwlist_white")]
        ])
    )

# ==================== 注册处理器 ====================

def register_settings_handlers(application):
    """注册设置处理器"""
    # 主菜单
    application.add_handler(CallbackQueryHandler(settings_menu, pattern="^settings$"))
    
    # AI 设置
    application.add_handler(CallbackQueryHandler(settings_ai, pattern="^settings_ai$"))
    application.add_handler(CallbackQueryHandler(settings_ai_api, pattern="^settings_ai_api$"))
    application.add_handler(CallbackQueryHandler(ai_model_add, pattern="^ai_model_add$"))
    application.add_handler(CallbackQueryHandler(ai_model_list, pattern="^ai_model_list$"))
    application.add_handler(CallbackQueryHandler(ai_model_detail, pattern=r"^ai_model_detail_"))
    application.add_handler(CallbackQueryHandler(ai_model_check, pattern=r"^ai_model_check_"))
    application.add_handler(CallbackQueryHandler(ai_model_check_all, pattern="^ai_model_check_all$"))
    application.add_handler(CallbackQueryHandler(ai_model_del_invalid, pattern="^ai_model_del_invalid$"))
    application.add_handler(CallbackQueryHandler(ai_model_del_confirm, pattern=r"^ai_model_del_confirm_"))
    application.add_handler(CallbackQueryHandler(ai_model_del_do, pattern=r"^ai_model_del_do_"))
    application.add_handler(CallbackQueryHandler(ai_model_set_default, pattern="^ai_model_set_default$"))
    application.add_handler(CallbackQueryHandler(ai_set_role, pattern=r"^ai_set_role_"))
    application.add_handler(CallbackQueryHandler(ai_role_set, pattern=r"^ai_role_(default|secondary|backup|clear)_"))
    application.add_handler(CallbackQueryHandler(ai_select_model, pattern=r"^ai_select_model_"))
    application.add_handler(CallbackQueryHandler(ai_model_manual, pattern="^ai_model_manual$"))
    
    # Prompt 设置
    application.add_handler(CallbackQueryHandler(settings_ai_prompt, pattern="^settings_ai_prompt$"))
    application.add_handler(CallbackQueryHandler(prompt_view, pattern=r"^prompt_view_"))
    application.add_handler(CallbackQueryHandler(prompt_edit_start, pattern=r"^prompt_edit_"))
    application.add_handler(CallbackQueryHandler(prompt_reset, pattern=r"^prompt_reset_(?!all)"))
    application.add_handler(CallbackQueryHandler(prompt_reset_all, pattern="^prompt_reset_all$"))
    
    # Bot 设置
    application.add_handler(CallbackQueryHandler(settings_bot, pattern="^settings_bot$"))
    application.add_handler(CallbackQueryHandler(settings_page_size, pattern="^settings_page_size$"))
    application.add_handler(CallbackQueryHandler(settings_poll_interval, pattern="^settings_poll_interval$"))
    application.add_handler(CallbackQueryHandler(settings_admins, pattern="^settings_admins$"))
    application.add_handler(CallbackQueryHandler(admin_add, pattern="^admin_add$"))
    application.add_handler(CallbackQueryHandler(admin_list, pattern="^admin_list$"))
    application.add_handler(CallbackQueryHandler(admin_detail, pattern=r"^admin_detail_"))
    application.add_handler(CallbackQueryHandler(admin_del_confirm, pattern=r"^admin_del_confirm_"))
    application.add_handler(CallbackQueryHandler(admin_del_do, pattern=r"^admin_del_do_"))
    
    # 黑白名单
    application.add_handler(CallbackQueryHandler(settings_bwlist, pattern="^settings_bwlist$"))
    application.add_handler(CallbackQueryHandler(bwlist_menu, pattern=r"^bwlist_(black|white)$"))
    application.add_handler(CallbackQueryHandler(blacklist_add, pattern="^blacklist_add$"))
    application.add_handler(CallbackQueryHandler(whitelist_add, pattern="^whitelist_add$"))
    application.add_handler(CallbackQueryHandler(blacklist_view, pattern="^blacklist_view$"))
    application.add_handler(CallbackQueryHandler(whitelist_view, pattern="^whitelist_view$"))
    application.add_handler(CallbackQueryHandler(blacklist_detail, pattern=r"^blacklist_detail_"))
    application.add_handler(CallbackQueryHandler(whitelist_detail, pattern=r"^whitelist_detail_"))
    application.add_handler(CallbackQueryHandler(blacklist_del, pattern=r"^blacklist_del_"))
    application.add_handler(CallbackQueryHandler(whitelist_del, pattern=r"^whitelist_del_"))
    application.add_handler(CallbackQueryHandler(blacklist_skip_reason, pattern="^blacklist_skip_reason$"))
    application.add_handler(CallbackQueryHandler(whitelist_skip_reason, pattern="^whitelist_skip_reason$"))
    
    # 其他设置
    application.add_handler(CallbackQueryHandler(settings_other, pattern="^settings_other$"))
    application.add_handler(CallbackQueryHandler(settings_logs, pattern="^settings_logs$"))
    application.add_handler(CallbackQueryHandler(settings_clear_cache, pattern="^settings_clear_cache$"))
    application.add_handler(CallbackQueryHandler(settings_max_tags, pattern="^settings_max_tags$"))
    application.add_handler(CallbackQueryHandler(settings_max_summary, pattern="^settings_max_summary$"))
    
    # 设置输入处理器
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_settings_input
    ), group=3)