"""邮箱服务商预设配置"""
from typing import Dict, Any, List

# 邮箱服务商预设
PROVIDERS: Dict[str, Dict[str, Any]] = {
    "outlook": {
        "name": "Outlook / Hotmail",
        "imap_host": "outlook.office365.com",
        "imap_port": 993,
        "smtp_host": "smtp.office365.com",
        "smtp_port": 587,
        "use_ssl": True,
        "guide": """📧 *Outlook / Hotmail 添加指南*

1. 登录 Outlook 网页版
2. 进入「设置」→「查看所有 Outlook 设置」
3. 选择「邮件」→「同步电子邮件」
4. 确保「POP 和 IMAP」中的 IMAP 已启用

⚠️ *重要提示：*
• 如果开启了两步验证，需要创建「应用专用密码」
• 路径：Microsoft 账户 → 安全 → 高级安全选项 → 应用密码
• 使用应用密码而非账户密码登录"""
    },
    
    "microsoft365": {
        "name": "Microsoft 365 / Exchange",
        "imap_host": "outlook.office365.com",
        "imap_port": 993,
        "smtp_host": "smtp.office365.com",
        "smtp_port": 587,
        "use_ssl": True,
        "guide": """📧 *Microsoft 365 添加指南*

1. 登录 Microsoft 365 管理中心
2. 确认账户已启用 IMAP 和 SMTP AUTH
3. 管理员可能需要在 Exchange 管理中心启用相关协议

⚠️ *重要提示：*
• 企业账户可能需要管理员授权
• 如果开启了两步验证，需要创建「应用专用密码」
• 某些组织可能禁用了基本身份验证，需联系管理员"""
    },
    
    "gmail": {
        "name": "Gmail",
        "imap_host": "imap.gmail.com",
        "imap_port": 993,
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
        "use_ssl": True,
        "guide": """📧 *Gmail 添加指南*

1. 登录 Gmail 网页版
2. 进入「设置」→「查看所有设置」
3. 选择「转发和 POP/IMAP」标签
4. 启用「IMAP 访问」

⚠️ *重要提示：*
• 必须使用「应用专用密码」（不能用账户密码）
• 路径：Google 账户 → 安全性 → 两步验证 → 应用专用密码
• 如未开启两步验证，需先开启才能创建应用密码
• 选择「邮件」和「其他设备」生成密码"""
    },
    
    "yahoo": {
        "name": "Yahoo Mail",
        "imap_host": "imap.mail.yahoo.com",
        "imap_port": 993,
        "smtp_host": "smtp.mail.yahoo.com",
        "smtp_port": 587,
        "use_ssl": True,
        "guide": """📧 *Yahoo Mail 添加指南*

1. 登录 Yahoo Mail 网页版
2. 进入「设置」→「更多设置」
3. 选择「邮箱」→ 你的邮箱地址
4. 在「IMAP」部分确认已启用

⚠️ *重要提示：*
• 需要生成「应用专用密码」
• 路径：Yahoo 账户 → 账户安全 → 生成应用密码
• 使用应用密码而非账户密码"""
    },
    
    "163": {
        "name": "网易 163 邮箱",
        "imap_host": "imap.163.com",
        "imap_port": 993,
        "smtp_host": "smtp.163.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *网易 163 邮箱添加指南*

1. 登录 163 邮箱网页版
2. 进入「设置」→「POP3/SMTP/IMAP」
3. 开启「IMAP/SMTP 服务」
4. 按提示设置「授权码」

⚠️ *重要提示：*
• 必须使用「授权码」而非邮箱密码
• 授权码在开启 IMAP 服务时生成
• 请妥善保存授权码，丢失需重新生成"""
    },
    
    "126": {
        "name": "网易 126 邮箱",
        "imap_host": "imap.126.com",
        "imap_port": 993,
        "smtp_host": "smtp.126.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *网易 126 邮箱添加指南*

1. 登录 126 邮箱网页版
2. 进入「设置」→「POP3/SMTP/IMAP」
3. 开启「IMAP/SMTP 服务」
4. 按提示设置「授权码」

⚠️ *重要提示：*
• 必须使用「授权码」而非邮箱密码
• 授权码在开启 IMAP 服务时生成"""
    },
    
    "qq": {
        "name": "QQ 邮箱",
        "imap_host": "imap.qq.com",
        "imap_port": 993,
        "smtp_host": "smtp.qq.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *QQ 邮箱添加指南*

1. 登录 QQ 邮箱网页版
2. 进入「设置」→「账户」
3. 找到「POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务」
4. 开启「IMAP/SMTP 服务」
5. 按提示生成「授权码」

⚠️ *重要提示：*
• 必须使用「授权码」而非 QQ 密码
• 需要通过手机验证生成授权码
• 授权码只显示一次，请妥善保存"""
    },
    
    "foxmail": {
        "name": "Foxmail 邮箱",
        "imap_host": "imap.qq.com",
        "imap_port": 993,
        "smtp_host": "smtp.qq.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *Foxmail 邮箱添加指南*

Foxmail 邮箱使用 QQ 邮箱的服务器：

1. 登录 Foxmail 邮箱网页版
2. 进入「设置」→「账户」
3. 开启「IMAP/SMTP 服务」
4. 生成「授权码」

⚠️ *重要提示：*
• 必须使用「授权码」而非密码
• 服务器配置与 QQ 邮箱相同"""
    },
    
    "aliyun": {
        "name": "阿里云企业邮箱",
        "imap_host": "imap.qiye.aliyun.com",
        "imap_port": 993,
        "smtp_host": "smtp.qiye.aliyun.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *阿里云企业邮箱添加指南*

1. 登录阿里云企业邮箱
2. 进入「设置」→「账户设置」
3. 确认 IMAP 服务已开启

⚠️ *重要提示：*
• 使用邮箱密码登录
• 如有安全设置，可能需要开启「允许第三方客户端登录」"""
    },
    
    "zoho": {
        "name": "Zoho Mail",
        "imap_host": "imap.zoho.com",
        "imap_port": 993,
        "smtp_host": "smtp.zoho.com",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *Zoho Mail 添加指南*

1. 登录 Zoho Mail
2. 进入「设置」→「邮件账户」
3. 选择「IMAP 访问」并启用

⚠️ *重要提示：*
• 如开启两步验证，需生成应用专用密码
• 路径：Zoho 账户 → 安全 → 应用专用密码"""
    },
    
    "icloud": {
        "name": "iCloud 邮箱",
        "imap_host": "imap.mail.me.com",
        "imap_port": 993,
        "smtp_host": "smtp.mail.me.com",
        "smtp_port": 587,
        "use_ssl": True,
        "guide": """📧 *iCloud 邮箱添加指南*

1. 登录 Apple ID 账户页面 (appleid.apple.com)
2. 进入「安全」部分
3. 生成「应用专用密码」

⚠️ *重要提示：*
• 必须使用「应用专用密码」
• 需要开启双重认证才能生成应用密码
• 邮箱地址可能是 @icloud.com 或 @me.com"""
    },
    
    "custom": {
        "name": "自定义服务器",
        "imap_host": "",
        "imap_port": 993,
        "smtp_host": "",
        "smtp_port": 465,
        "use_ssl": True,
        "guide": """📧 *自定义服务器添加指南*

请准备以下信息：
• IMAP 服务器地址和端口
• SMTP 服务器地址和端口
• 是否使用 SSL/TLS

⚠️ *常见端口：*
• IMAP SSL: 993
• IMAP 非加密: 143
• SMTP SSL: 465
• SMTP TLS: 587"""
    }
}

def get_provider_list() -> List[Dict[str, str]]:
    """获取服务商列表"""
    return [
        {"id": key, "name": value["name"]}
        for key, value in PROVIDERS.items()
    ]

def get_provider(provider_id: str) -> Dict[str, Any]:
    """获取服务商配置"""
    return PROVIDERS.get(provider_id, PROVIDERS["custom"])

def get_provider_guide(provider_id: str) -> str:
    """获取服务商添加指南"""
    provider = PROVIDERS.get(provider_id, PROVIDERS["custom"])
    return provider.get("guide", "")

def guess_provider_by_email(email: str) -> str:
    """根据邮箱地址猜测服务商"""
    email_lower = email.lower()
    domain = email_lower.split('@')[-1] if '@' in email_lower else ''
    
    provider_map = {
        'outlook.com': 'outlook',
        'hotmail.com': 'outlook',
        'live.com': 'outlook',
        'msn.com': 'outlook',
        'outlook.cn': 'microsoft365',
        'gmail.com': 'gmail',
        'googlemail.com': 'gmail',
        'yahoo.com': 'yahoo',
        'yahoo.cn': 'yahoo',
        'yahoo.com.cn': 'yahoo',
        '163.com': '163',
        '126.com': '126',
        'yeah.net': '163',
        'qq.com': 'qq',
        'foxmail.com': 'foxmail',
        'vip.qq.com': 'qq',
        'aliyun.com': 'aliyun',
        'zoho.com': 'zoho',
        'icloud.com': 'icloud',
        'me.com': 'icloud',
        'mac.com': 'icloud',
    }
    
    for suffix, provider in provider_map.items():
        if domain.endswith(suffix):
            return provider
    
    return 'custom'