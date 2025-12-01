"""账户管理处理器"""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, CallbackQueryHandler, MessageHandler, filters
from telegram.constants import ParseMode
from datetime import datetime
import uuid

from ..config import config, EmailAccount
from ..database import db
from ..services.mail_service import mail_service
from ..providers import get_provider_list, get_provider, get_provider_guide
from ..utils import (
    validate_email,
    create_back_keyboard,
    escape_html,
    format_account_info
)
from .start import check_admin

# 账户添加状态
STATE_SELECT_PROTOCOL = "account_select_protocol"
STATE_SHOW_GUIDE = "account_show_guide"
STATE_INPUT_EMAIL = "account_input_email"
STATE_INPUT_PASSWORD = "account_input_password"
STATE_CUSTOM_IMAP_HOST = "account_custom_imap_host"
STATE_CUSTOM_IMAP_PORT = "account_custom_imap_port"
STATE_CUSTOM_SMTP_HOST = "account_custom_smtp_host"
STATE_CUSTOM_SMTP_PORT = "account_custom_smtp_port"

async def accounts_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """账户管理菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    # 清除状态
    await db.clear_user_state(update.effective_user.id)
    
    keyboard = [
        [InlineKeyboardButton("➕ 增加邮箱", callback_data="account_add")],
        [InlineKeyboardButton("🗑 删除邮箱", callback_data="account_delete")],
        [InlineKeyboardButton("🔍 检查邮箱状态", callback_data="account_check")],
        [InlineKeyboardButton("🔙 返回", callback_data="main_menu")]
    ]
    
    total = len(config.email_accounts)
    active = len([a for a in config.email_accounts if a.is_active])
    
    text = f"""📧 <b>管理账户</b>

当前账户：{total} 个（{active} 个生效）

请选择操作："""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """开始添加账户 - 选择服务商"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    await db.clear_user_state(update.effective_user.id)
    
    providers = get_provider_list()
    
    keyboard = []
    for p in providers:
        keyboard.append([
            InlineKeyboardButton(p['name'], callback_data=f"account_provider_{p['id']}")
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="accounts")])
    
    text = """➕ <b>添加邮箱</b>

请选择邮箱服务商：

<i>选择服务商后将自动配置服务器参数</i>"""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_select_provider(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """选择服务商后，选择协议"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    provider_id = query.data.replace("account_provider_", "")
    provider = get_provider(provider_id)
    
    await db.set_user_state(update.effective_user.id, STATE_SELECT_PROTOCOL, {
        'provider_id': provider_id,
        'provider_name': provider['name']
    })
    
    keyboard = [
        [InlineKeyboardButton("📥 IMAP（推荐）", callback_data="account_protocol_imap")],
        [InlineKeyboardButton("📥 POP3", callback_data="account_protocol_pop3")],
        [InlineKeyboardButton("🔙 返回", callback_data="account_add")]
    ]
    
    text = f"""➕ <b>添加邮箱</b>

📧 <b>服务商：</b>{provider['name']}

请选择收件协议：

• <b>IMAP</b>（推荐）- 支持同步，邮件保留在服务器
• <b>POP3</b> - 下载后可从服务器删除"""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_select_protocol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """选择协议后，显示指南"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    protocol = query.data.replace("account_protocol_", "")
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期，请重新操作",
            reply_markup=create_back_keyboard("account_add")
        )
        return
    
    data = state_data['data']
    data['protocol'] = protocol
    
    guide = get_provider_guide(data['provider_id'])
    
    await db.set_user_state(user_id, STATE_SHOW_GUIDE, data)
    
    text = f"""➕ <b>添加邮箱</b>

📧 <b>服务商：</b>{data['provider_name']}
📡 <b>协议：</b>{protocol.upper()}

{guide}"""
    
    keyboard = [
        [InlineKeyboardButton("✅ 我已了解，继续", callback_data="account_guide_done")],
        [InlineKeyboardButton("🔙 返回", callback_data="account_add")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_guide_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """确认指南后，输入邮箱"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        await query.edit_message_text(
            "❌ 状态已过期，请重新操作",
            reply_markup=create_back_keyboard("account_add")
        )
        return
    
    data = state_data['data']
    await db.set_user_state(user_id, STATE_INPUT_EMAIL, data)
    
    text = f"""➕ <b>添加邮箱</b>

📧 <b>服务商：</b>{data['provider_name']}
📡 <b>协议：</b>{data['protocol'].upper()}

请输入邮箱地址："""
    
    keyboard = [[InlineKeyboardButton("❌ 取消", callback_data="accounts")]]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_account_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """处理账户添加输入"""
    if not await check_admin(update):
        return
    
    user_id = update.effective_user.id
    state_data = await db.get_user_state(user_id)
    
    if not state_data:
        return
    
    state = state_data['state']
    data = state_data['data']
    text = update.message.text.strip()
    
    if state == STATE_INPUT_EMAIL:
        # 验证邮箱
        valid, error = validate_email(text)
        if not valid:
            await update.message.reply_text(
                f"❌ {error}\n\n请重新输入邮箱地址：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
            return
        
        # 检查是否已存在
        for account in config.email_accounts:
            if account.email.lower() == text.lower():
                await update.message.reply_text(
                    "❌ 该邮箱已添加，请勿重复添加\n\n请输入其他邮箱地址：",
                    reply_markup=InlineKeyboardMarkup([
                        [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                    ])
                )
                return
        
        data['email'] = text
        
        # 如果是自定义服务商，需要输入服务器信息
        if data['provider_id'] == 'custom':
            await db.set_user_state(user_id, STATE_CUSTOM_IMAP_HOST, data)
            await update.message.reply_text(
                f"📧 <b>邮箱：</b>{escape_html(text)}\n\n"
                "请输入 IMAP 服务器地址：\n\n"
                "<i>例如：imap.example.com</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
        else:
            await db.set_user_state(user_id, STATE_INPUT_PASSWORD, data)
            await update.message.reply_text(
                f"📧 <b>邮箱：</b>{escape_html(text)}\n\n"
                "请输入密码或授权码：\n\n"
                "<i>⚠️ 大多数邮箱需要使用「授权码」或「应用专用密码」</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
    
    elif state == STATE_CUSTOM_IMAP_HOST:
        data['custom_imap_host'] = text
        await db.set_user_state(user_id, STATE_CUSTOM_IMAP_PORT, data)
        await update.message.reply_text(
            "请输入 IMAP 端口号：\n\n"
            "<i>SSL 通常为 993，非加密为 143</i>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
            ])
        )
    
    elif state == STATE_CUSTOM_IMAP_PORT:
        try:
            port = int(text)
            if port < 1 or port > 65535:
                raise ValueError()
            data['custom_imap_port'] = port
            await db.set_user_state(user_id, STATE_CUSTOM_SMTP_HOST, data)
            await update.message.reply_text(
                "请输入 SMTP 服务器地址：\n\n"
                "<i>例如：smtp.example.com</i>",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
        except:
            await update.message.reply_text(
                "❌ 端口号无效，请输入 1-65535 之间的数字：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
    
    elif state == STATE_CUSTOM_SMTP_HOST:
        data['custom_smtp_host'] = text
        await db.set_user_state(user_id, STATE_CUSTOM_SMTP_PORT, data)
        await update.message.reply_text(
            "请输入 SMTP 端口号：\n\n"
            "<i>SSL 通常为 465，TLS 为 587</i>",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
            ])
        )
    
    elif state == STATE_CUSTOM_SMTP_PORT:
        try:
            port = int(text)
            if port < 1 or port > 65535:
                raise ValueError()
            data['custom_smtp_port'] = port
            await db.set_user_state(user_id, STATE_INPUT_PASSWORD, data)
            await update.message.reply_text(
                f"📧 <b>邮箱：</b>{escape_html(data['email'])}\n"
                f"🖥 <b>IMAP：</b>{data['custom_imap_host']}:{data['custom_imap_port']}\n"
                f"📤 <b>SMTP：</b>{data['custom_smtp_host']}:{port}\n\n"
                "请输入密码或授权码：",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
        except:
            await update.message.reply_text(
                "❌ 端口号无效，请输入 1-65535 之间的数字：",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("❌ 取消", callback_data="accounts")]
                ])
            )
    
    elif state == STATE_INPUT_PASSWORD:
        # 获取服务商配置
        provider = get_provider(data['provider_id'])
        
        # 构建账户配置
        if data['provider_id'] == 'custom':
            imap_host = data['custom_imap_host']
            imap_port = data['custom_imap_port']
            smtp_host = data['custom_smtp_host']
            smtp_port = data['custom_smtp_port']
        else:
            imap_host = provider['imap_host']
            imap_port = provider['imap_port']
            smtp_host = provider['smtp_host']
            smtp_port = provider['smtp_port']
        
        # 创建账户对象
        account = EmailAccount(
            id=str(uuid.uuid4()),
            email=data['email'],
            password_encrypted=config.encrypt(text),
            provider=data['provider_name'],
            protocol=data['protocol'],
            imap_host=imap_host,
            imap_port=imap_port,
            smtp_host=smtp_host,
            smtp_port=smtp_port,
            use_ssl=provider.get('use_ssl', True),
            is_active=False,
            last_check=None,
            last_error=None
        )
        
        # 显示验证中
        checking_msg = await update.message.reply_text("⏳ 正在验证邮箱连接...")
        
        # 测试连接
        imap_ok, smtp_ok, error = await mail_service.test_connection(account)
        
        if imap_ok and smtp_ok:
            # 连接成功，保存账户
            account.is_active = True
            account.last_check = datetime.now().isoformat()
            config.email_accounts.append(account)
            config.save()
            
            await db.clear_user_state(user_id)
            
            await checking_msg.edit_text(
                f"""✅ <b>邮箱添加成功</b>

📧 <b>邮箱：</b>{escape_html(account.email)}
📡 <b>协议：</b>{account.protocol.upper()}
✅ <b>IMAP：</b>连接正常
✅ <b>SMTP：</b>连接正常

邮箱已启用，将开始接收邮件。""",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ 继续添加", callback_data="account_add")],
                    [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
                ])
            )
        elif imap_ok:
            # IMAP 成功但 SMTP 失败
            account.is_active = True
            account.last_check = datetime.now().isoformat()
            account.last_error = f"SMTP: {error}"
            config.email_accounts.append(account)
            config.save()
            
            await db.clear_user_state(user_id)
            
            await checking_msg.edit_text(
                f"""⚠️ <b>邮箱部分添加成功</b>

📧 <b>邮箱：</b>{escape_html(account.email)}
✅ <b>IMAP：</b>连接正常
❌ <b>SMTP：</b>{escape_html(error)}

邮箱已启用，可以接收邮件，但发件功能可能不可用。""",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("➕ 继续添加", callback_data="account_add")],
                    [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
                ])
            )
        else:
            # 连接失败
            await db.clear_user_state(user_id)
            
            # 构建错误提示
            error_tips = """
<b>可能的原因：</b>
• 密码/授权码错误
• 未开启 IMAP/SMTP 服务
• 未使用应用专用密码
• 服务器地址或端口错误
• 网络连接问题"""
            
            await checking_msg.edit_text(
                f"""❌ <b>邮箱连接失败</b>

<b>错误信息：</b>{escape_html(error)}
{error_tips}""",
                parse_mode=ParseMode.HTML,
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 重试", callback_data=f"account_provider_{data['provider_id']}")],
                    [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
                ])
            )

async def account_delete_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """删除邮箱菜单"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.email_accounts:
        await query.edit_message_text(
            "📧 暂无邮箱账户",
            reply_markup=create_back_keyboard("accounts")
        )
        return
    
    keyboard = []
    for account in config.email_accounts:
        status = "✅" if account.is_active else "❌"
        keyboard.append([
            InlineKeyboardButton(
                f"{status} {account.email}",
                callback_data=f"account_del_confirm_{account.id}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="accounts")])
    
    text = """🗑 <b>删除邮箱</b>

选择要删除的邮箱：

<i>⚠️ 删除后该邮箱的所有邮件记录将保留</i>"""
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_delete_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """确认删除邮箱"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    account_id = query.data.replace("account_del_confirm_", "")
    
    # 查找账户
    account = None
    for a in config.email_accounts:
        if a.id == account_id:
            account = a
            break
    
    if not account:
        await query.edit_message_text(
            "❌ 账户不存在",
            reply_markup=create_back_keyboard("account_delete")
        )
        return
    
    text = f"""⚠️ <b>确认删除</b>

确定要删除以下邮箱吗？

📧 <b>邮箱：</b>{escape_html(account.email)}
🏢 <b>服务商：</b>{escape_html(account.provider)}

<i>此操作不可撤销</i>"""
    
    keyboard = [
        [
            InlineKeyboardButton("✅ 确认删除", callback_data=f"account_del_do_{account_id}"),
            InlineKeyboardButton("❌ 取消", callback_data="account_delete")
        ]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_delete_do(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """执行删除邮箱"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    account_id = query.data.replace("account_del_do_", "")
    
    # 查找并删除账户
    account_email = None
    for i, a in enumerate(config.email_accounts):
        if a.id == account_id:
            account_email = a.email
            config.email_accounts.pop(i)
            config.save()
            break
    
    if account_email:
        text = f"✅ 邮箱 {escape_html(account_email)} 已删除"
    else:
        text = "❌ 账户不存在或已删除"
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
        ])
    )

async def account_check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """检查所有邮箱状态"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    if not config.email_accounts:
        await query.edit_message_text(
            "📧 暂无邮箱账户",
            reply_markup=create_back_keyboard("accounts")
        )
        return
    
    # 显示检查中
    await query.edit_message_text("⏳ 正在检查所有邮箱状态...")
    
    results = []
    invalid_accounts = []
    
    for account in config.email_accounts:
        imap_ok, smtp_ok, error = await mail_service.test_connection(account)
        
        account.last_check = datetime.now().isoformat()
        
        if imap_ok and smtp_ok:
            account.is_active = True
            account.last_error = None
            results.append(f"✅ {account.email}")
        elif imap_ok:
            account.is_active = True
            account.last_error = f"SMTP: {error}"
            results.append(f"⚠️ {account.email} (SMTP 异常)")
        else:
            account.is_active = False
            account.last_error = error
            results.append(f"❌ {account.email}")
            invalid_accounts.append(account)
    
    config.save()
    
    # 构建结果
    text = "🔍 <b>邮箱状态检查结果</b>\n\n"
    text += "\n".join(results)
    
    keyboard = []
    
    if invalid_accounts:
        text += "\n\n<b>异常账户：</b>"
        for acc in invalid_accounts:
            keyboard.append([
                InlineKeyboardButton(
                    f"🔧 {acc.email}",
                    callback_data=f"account_detail_{acc.id}"
                )
            ])
    
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data="accounts")])
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """查看账户详情"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    account_id = query.data.replace("account_detail_", "")
    
    # 查找账户
    account = None
    for a in config.email_accounts:
        if a.id == account_id:
            account = a
            break
    
    if not account:
        await query.edit_message_text(
            "❌ 账户不存在",
            reply_markup=create_back_keyboard("accounts")
        )
        return
    
    text = format_account_info(account)
    
    keyboard = [
        [InlineKeyboardButton("🔄 重新检测", callback_data=f"account_recheck_{account_id}")],
        [InlineKeyboardButton("🗑 删除账户", callback_data=f"account_del_confirm_{account_id}")],
        [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def account_recheck(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """重新检测单个账户"""
    query = update.callback_query
    await query.answer()
    
    if not await check_admin(update):
        return
    
    account_id = query.data.replace("account_recheck_", "")
    
    # 查找账户
    account = None
    for a in config.email_accounts:
        if a.id == account_id:
            account = a
            break
    
    if not account:
        await query.edit_message_text(
            "❌ 账户不存在",
            reply_markup=create_back_keyboard("accounts")
        )
        return
    
    await query.edit_message_text(f"⏳ 正在检测 {account.email}...")
    
    imap_ok, smtp_ok, error = await mail_service.test_connection(account)
    
    account.last_check = datetime.now().isoformat()
    
    if imap_ok and smtp_ok:
        account.is_active = True
        account.last_error = None
        result = "✅ 连接正常"
    elif imap_ok:
        account.is_active = True
        account.last_error = f"SMTP: {error}"
        result = f"⚠️ IMAP 正常，SMTP 异常\n\n错误：{error}"
    else:
        account.is_active = False
        account.last_error = error
        result = f"❌ 连接失败\n\n错误：{error}"
    
    config.save()
    
    text = f"""🔍 <b>检测结果</b>

📧 <b>邮箱：</b>{escape_html(account.email)}

{result}"""
    
    keyboard = [
        [InlineKeyboardButton("🔄 再次检测", callback_data=f"account_recheck_{account_id}")],
        [InlineKeyboardButton("🔙 返回", callback_data="accounts")]
    ]
    
    await query.edit_message_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

def register_account_handlers(application):
    """注册账户管理处理器"""
    application.add_handler(CallbackQueryHandler(accounts_menu, pattern="^accounts$"))
    application.add_handler(CallbackQueryHandler(account_add_start, pattern="^account_add$"))
    application.add_handler(CallbackQueryHandler(account_select_provider, pattern=r"^account_provider_"))
    application.add_handler(CallbackQueryHandler(account_select_protocol, pattern=r"^account_protocol_"))
    application.add_handler(CallbackQueryHandler(account_guide_done, pattern="^account_guide_done$"))
    application.add_handler(CallbackQueryHandler(account_delete_menu, pattern="^account_delete$"))
    application.add_handler(CallbackQueryHandler(account_delete_confirm, pattern=r"^account_del_confirm_"))
    application.add_handler(CallbackQueryHandler(account_delete_do, pattern=r"^account_del_do_"))
    application.add_handler(CallbackQueryHandler(account_check, pattern="^account_check$"))
    application.add_handler(CallbackQueryHandler(account_detail, pattern=r"^account_detail_"))
    application.add_handler(CallbackQueryHandler(account_recheck, pattern=r"^account_recheck_"))
    
    # 账户输入处理器
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_account_input
    ), group=2)