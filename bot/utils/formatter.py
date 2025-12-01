"""消息格式化工具"""
import re
import html
from typing import Optional, List
from datetime import datetime
import pytz

from ..config import config
from ..database import Email

def escape_markdown(text: str) -> str:
    """转义 Markdown 特殊字符"""
    if not text:
        return ""
    # Telegram MarkdownV2 需要转义的字符
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text

def escape_html(text: str) -> str:
    """转义 HTML 特殊字符"""
    if not text:
        return ""
    return html.escape(text)

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """截断文本"""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def format_datetime(dt_str: str, fmt: str = "%Y-%m-%d %H:%M") -> str:
    """格式化日期时间"""
    try:
        dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
        tz = pytz.timezone(config.timezone)
        dt_local = dt.astimezone(tz)
        return dt_local.strftime(fmt)
    except:
        return dt_str[:16] if dt_str else ""

def format_email_card(email: Email, show_full: bool = False) -> str:
    """格式化邮件卡片（精简邮件）"""
    lines = []
    
    # 标题
    lines.append("📧 <b>邮件详情</b>")
    lines.append("")
    
    # 发件人
    lines.append(f"👤 <b>发件人：</b>{escape_html(email.from_addr)}")
    
    # 收件人
    lines.append(f"📬 <b>收件人：</b>{escape_html(email.to_addr)}")
    
    # 原文标题
    lines.append(f"📌 <b>标题：</b>{escape_html(email.subject or '(无标题)')}")
    
    # 翻译标题（如果有）
    if email.subject_translated and email.subject_translated != email.subject:
        lines.append(f"🌐 <b>译文标题：</b>{escape_html(email.subject_translated)}")
    
    # 时间
    lines.append(f"🕐 <b>时间：</b>{format_datetime(email.received_time)}")
    
    # 分类
    classification_text = "⭐ 重要信息" if email.classification == 'important' else "📢 推销/垃圾"
    lines.append(f"📂 <b>分类：</b>{classification_text}")
    
    # 标签
    tags = email.get_tags_list()
    if tags:
        tags_text = " ".join(tags[:config.max_tags_per_mail])
        lines.append(f"🏷 <b>标签：</b>{escape_html(tags_text)}")
    
    lines.append("")
    
    # 摘要
    if email.summary:
        lines.append("<b>📝 摘要：</b>")
        summary = truncate_text(email.summary, config.max_summary_length)
        lines.append(escape_html(summary))
    
    return "\n".join(lines)

def format_email_brief(email: Email) -> str:
    """格式化邮件简要信息（用于推送 spam）"""
    lines = []
    
    lines.append("📨 <b>新邮件通知</b>")
    lines.append("")
    lines.append(f"👤 {escape_html(truncate_text(email.from_addr, 30))}")
    
    # 显示翻译后的标题或原标题
    title = email.subject_translated or email.subject or "(无标题)"
    lines.append(f"📌 {escape_html(truncate_text(title, 40))}")
    
    # 标签
    tags = email.get_tags_list()
    if tags:
        tags_text = " ".join(tags[:3])
        lines.append(f"🏷 {escape_html(tags_text)}")
    
    # 简短大意
    if email.summary:
        lines.append("")
        lines.append(f"💡 {escape_html(truncate_text(email.summary, 80))}")
    
    return "\n".join(lines)

def format_email_full(email: Email, show_translated: bool = False) -> str:
    """格式化完整邮件内容"""
    lines = []
    
    lines.append("📧 <b>邮件全文</b>")
    lines.append("")
    
    # 基本信息
    lines.append(f"👤 <b>发件人：</b>{escape_html(email.from_addr)}")
    lines.append(f"📬 <b>收件人：</b>{escape_html(email.to_addr)}")
    lines.append(f"📌 <b>标题：</b>{escape_html(email.subject or '(无标题)')}")
    
    if email.subject_translated and email.subject_translated != email.subject:
        lines.append(f"🌐 <b>译文标题：</b>{escape_html(email.subject_translated)}")
    
    lines.append(f"🕐 <b>时间：</b>{format_datetime(email.received_time)}")
    lines.append("")
    
    # 正文
    if show_translated and email.body_translated:
        lines.append("<b>📄 译文内容：</b>")
        lines.append("")
        content = email.body_translated
    else:
        lines.append("<b>📄 原文内容：</b>")
        lines.append("")
        content = email.body_text or "(无正文内容)"
    
    # 截断过长内容
    max_content_length = 3000
    if len(content) > max_content_length:
        content = content[:max_content_length] + "\n\n... (内容过长，已截断)"
    
    lines.append(escape_html(content))
    
    return "\n".join(lines)

def format_email_list_item(email: Email, index: int = 0) -> str:
    """格式化邮件列表项（用于按钮文本）"""
    # 优先显示翻译后的标题
    title = email.subject_translated or email.subject or "(无标题)"
    # 截断以适应按钮
    return truncate_text(title, 30)

def format_stats(stats) -> str:
    """格式化统计数据"""
    lines = []
    
    lines.append("📊 <b>运行统计</b>")
    lines.append("")
    
    # 账户统计
    lines.append("<b>📧 账户状态</b>")
    lines.append(f"  • 总账户数：{stats.total_accounts}")
    lines.append(f"  • 生效账户：{stats.active_accounts}")
    lines.append("")
    
    # 今日统计
    lines.append("<b>📅 今日数据</b>")
    lines.append(f"  • 收件：{stats.today_received}")
    lines.append(f"  • 推送：{stats.today_pushed}")
    lines.append(f"  • 发送：{stats.today_sent}")
    lines.append(f"  • 失败：{stats.today_failed}")
    lines.append("")
    
    # 本周统计
    lines.append("<b>📆 本周数据</b>")
    lines.append(f"  • 收件：{stats.week_received}")
    lines.append(f"  • 推送：{stats.week_pushed}")
    lines.append(f"  • 发送：{stats.week_sent}")
    lines.append(f"  • 失败：{stats.week_failed}")
    lines.append("")
    
    # 累计统计
    lines.append("<b>📈 累计数据</b>")
    lines.append(f"  • 收件：{stats.total_received}")
    lines.append(f"  • 推送：{stats.total_pushed}")
    lines.append(f"  • 发送：{stats.total_sent}")
    lines.append(f"  • 失败：{stats.total_failed}")
    lines.append("")
    
    # 分类分布
    lines.append("<b>📂 分类分布</b>")
    lines.append(f"  • 重要信息：{stats.important_count}")
    lines.append(f"  • 推销/垃圾：{stats.spam_count}")
    lines.append("")
    
    # 处理时延
    if stats.avg_process_time_ms > 0:
        lines.append("<b>⏱ 性能指标</b>")
        lines.append(f"  • 平均处理时延：{stats.avg_process_time_ms:.0f}ms")
        lines.append("")
    
    # 标签分布
    if stats.top_tags:
        lines.append("<b>🏷 热门标签 Top 10</b>")
        for tag, count in stats.top_tags:
            lines.append(f"  • {tag}：{count}")
    
    return "\n".join(lines)

def format_account_info(account) -> str:
    """格式化账户信息"""
    lines = []
    
    lines.append("📧 <b>邮箱账户详情</b>")
    lines.append("")
    lines.append(f"📬 <b>邮箱：</b>{escape_html(account.email)}")
    lines.append(f"🏢 <b>服务商：</b>{escape_html(account.provider)}")
    lines.append(f"📡 <b>协议：</b>{account.protocol.upper()}")
    lines.append(f"🖥 <b>IMAP：</b>{account.imap_host}:{account.imap_port}")
    lines.append(f"📤 <b>SMTP：</b>{account.smtp_host}:{account.smtp_port}")
    
    status = "✅ 正常" if account.is_active else "❌ 已禁用"
    lines.append(f"📊 <b>状态：</b>{status}")
    
    if account.last_check:
        lines.append(f"🕐 <b>最后检查：</b>{format_datetime(account.last_check)}")
    
    if account.last_error:
        lines.append(f"⚠️ <b>最近错误：</b>{escape_html(truncate_text(account.last_error, 100))}")
    
    return "\n".join(lines)

def format_ai_model_info(model) -> str:
    """格式化 AI 模型信息"""
    lines = []
    
    lines.append("🤖 <b>AI 模型详情</b>")
    lines.append("")
    lines.append(f"📛 <b>名称：</b>{escape_html(model.name)}")
    lines.append(f"🌐 <b>Base URL：</b>{escape_html(model.base_url)}")
    lines.append(f"🔧 <b>模型：</b>{escape_html(model.model_name)}")
    
    roles = []
    if model.is_default:
        roles.append("默认")
    if model.is_secondary:
        roles.append("第二")
    if model.is_backup:
        roles.append("备用")
    
    if roles:
        lines.append(f"⭐ <b>角色：</b>{', '.join(roles)}")
    
    if model.last_check:
        lines.append(f"🕐 <b>最后检查：</b>{format_datetime(model.last_check)}")
    
    if model.last_error:
        lines.append(f"⚠️ <b>最近错误：</b>{escape_html(truncate_text(model.last_error, 100))}")
    
    return "\n".join(lines)

def format_help() -> str:
    """格式化帮助信息"""
    return """📚 <b>Telegram 邮件 Bot 帮助</b>

<b>🎯 功能简介</b>
在 Telegram 中收取、浏览、回复邮件，支持多邮箱账户和 AI 辅助功能。

<b>📋 主菜单说明</b>
• <b>查看收件箱</b> - 按重要级或邮箱查看邮件
• <b>发件</b> - 撰写并发送新邮件
• <b>管理账户</b> - 添加/删除/检查邮箱
• <b>查看统计</b> - 查看运行数据统计
• <b>设置</b> - AI、Bot、黑白名单等设置

<b>📧 添加邮箱要点</b>
• <b>Gmail</b>：需使用应用专用密码
• <b>Outlook/M365</b>：开启两步验证后需应用密码
• <b>QQ/163/126</b>：需使用授权码
• <b>iCloud</b>：需使用应用专用密码

<b>💬 快速回复</b>
在邮件消息下直接发送：
<code>/reply 你的回复内容</code>
即可回复该邮件，正文支持 Markdown。

<b>📄 分页说明</b>
列表超过设定数量时自动分页，使用「上一页」「下一页」按钮翻页。

<b>⚠️ 常见错误</b>
• <b>LOGIN failed</b>：检查密码/授权码是否正确
• <b>IMAP not enabled</b>：需在邮箱设置中开启 IMAP
• <b>SMTP AUTH failed</b>：需开启 SMTP 认证

<b>👥 权限说明</b>
仅管理员列表中的用户可使用本 Bot。

<b>🔧 命令列表</b>
• /start 或 /menu - 打开主菜单
• /help - 显示本帮助
• /reply - 回复邮件"""

def format_blackwhite_list_item(item) -> str:
    """格式化黑白名单项"""
    lines = []
    
    type_text = "🚫 黑名单" if item.type == 'black' else "✅ 白名单"
    lines.append(f"<b>{type_text}</b>")
    lines.append("")
    lines.append(f"📧 <b>规则：</b>{escape_html(item.pattern)}")
    lines.append(f"📝 <b>原因：</b>{escape_html(item.reason or '未填写')}")
    lines.append(f"🕐 <b>添加时间：</b>{format_datetime(item.added_time)}")
    
    return "\n".join(lines)