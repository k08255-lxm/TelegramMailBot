"""配置管理模块"""
import json
import os
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass, field
from cryptography.fernet import Fernet
import base64
import hashlib

@dataclass
class AIModel:
    """AI模型配置"""
    id: str
    name: str
    base_url: str
    api_key: str
    model_name: str
    is_default: bool = False
    is_secondary: bool = False
    is_backup: bool = False
    last_error: Optional[str] = None
    last_check: Optional[str] = None

@dataclass
class EmailAccount:
    """邮箱账户配置"""
    id: str
    email: str
    password_encrypted: str
    provider: str
    protocol: str  # imap or pop3
    imap_host: str
    imap_port: int
    smtp_host: str
    smtp_port: int
    use_ssl: bool = True
    is_active: bool = True
    last_check: Optional[str] = None
    last_error: Optional[str] = None

@dataclass
class Prompts:
    """AI Prompt配置"""
    classification: str = """你是一个邮件分类助手。请将邮件分为两类：
1. 重要信息：包括工作邮件、账单、重要通知、个人往来等需要关注的邮件
2. spam/推销：包括广告、营销邮件、订阅推送、垃圾邮件等

请只回复"重要信息"或"spam/推销"，不要有其他内容。"""

    summary: str = """请用简洁的中文总结这封邮件的主旨，不超过100字。直接输出总结内容，不要有前缀。"""

    translation: str = """请将以下邮件内容翻译成简体中文，保持原文格式和段落结构。直接输出翻译结果。"""

    title_translation: str = """请将以下邮件标题翻译成简体中文，保持简洁。直接输出翻译结果，不要有引号或其他标点。"""

    auto_tags: str = """请为这封邮件生成1-5个主题标签，用于分类和检索。
要求：
- 每个标签以#开头
- 标签简短有辨识度（2-4个字）
- 标签之间用空格分隔
- 避免过于细化的标签

示例输出：#账单 #工作 #会议

请直接输出标签，不要有其他内容。"""

@dataclass
class BlackWhiteListItem:
    """黑白名单项"""
    id: str
    type: str  # 'black' or 'white'
    pattern: str  # email or domain
    reason: str
    added_time: str

class Config:
    """配置管理类"""
    
    _instance = None
    _config_path: Path
    _encryption_key: bytes
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        
        self._config_path = Path(os.environ.get(
            'CONFIG_PATH', 
            '/opt/telegram-mail-bot/config.json'
        ))
        self._data_dir = Path('/opt/telegram-mail-bot/data')
        self._log_dir = Path('/opt/telegram-mail-bot/logs')
        
        # 生成加密密钥
        key_file = self._data_dir / '.key'
        if key_file.exists():
            self._encryption_key = key_file.read_bytes()
        else:
            self._encryption_key = Fernet.generate_key()
            self._data_dir.mkdir(parents=True, exist_ok=True)
            key_file.write_bytes(self._encryption_key)
            os.chmod(key_file, 0o600)
        
        self._fernet = Fernet(self._encryption_key)
        
        # 默认配置
        self.bot_token: str = ""
        self.admin_ids: List[int] = []
        self.poll_interval_minutes: int = 10
        self.page_size: int = 8
        self.timezone: str = "Asia/Shanghai"
        self.max_tags_per_mail: int = 5
        self.max_summary_length: int = 200
        self.inbox_page_size: int = 8
        
        self.ai_models: List[AIModel] = []
        self.email_accounts: List[EmailAccount] = []
        self.prompts: Prompts = Prompts()
        self.blacklist: List[BlackWhiteListItem] = []
        self.whitelist: List[BlackWhiteListItem] = []
        
        self.load()
    
    def encrypt(self, text: str) -> str:
        """加密文本"""
        return self._fernet.encrypt(text.encode()).decode()
    
    def decrypt(self, encrypted: str) -> str:
        """解密文本"""
        return self._fernet.decrypt(encrypted.encode()).decode()
    
    def load(self):
        """加载配置"""
        if not self._config_path.exists():
            return
        
        try:
            with open(self._config_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.bot_token = data.get('bot_token', '')
            self.admin_ids = data.get('admin_ids', [])
            self.poll_interval_minutes = data.get('poll_interval_minutes', 10)
            self.page_size = data.get('page_size', 8)
            self.timezone = data.get('timezone', 'Asia/Shanghai')
            self.max_tags_per_mail = data.get('max_tags_per_mail', 5)
            self.max_summary_length = data.get('max_summary_length', 200)
            self.inbox_page_size = data.get('inbox_page_size', 8)
            
            if 'data_dir' in data:
                self._data_dir = Path(data['data_dir'])
            if 'log_dir' in data:
                self._log_dir = Path(data['log_dir'])
            
            # 加载AI模型
            self.ai_models = []
            for m in data.get('ai_models', []):
                self.ai_models.append(AIModel(**m))
            
            # 加载邮箱账户
            self.email_accounts = []
            for a in data.get('email_accounts', []):
                self.email_accounts.append(EmailAccount(**a))
            
            # 加载Prompts
            if 'prompts' in data:
                p = data['prompts']
                self.prompts = Prompts(
                    classification=p.get('classification', Prompts.classification),
                    summary=p.get('summary', Prompts.summary),
                    translation=p.get('translation', Prompts.translation),
                    title_translation=p.get('title_translation', Prompts.title_translation),
                    auto_tags=p.get('auto_tags', Prompts.auto_tags)
                )
            
            # 加载黑白名单
            self.blacklist = [BlackWhiteListItem(**i) for i in data.get('blacklist', [])]
            self.whitelist = [BlackWhiteListItem(**i) for i in data.get('whitelist', [])]
            
        except Exception as e:
            print(f"加载配置失败: {e}")
    
    def save(self):
        """保存配置"""
        data = {
            'bot_token': self.bot_token,
            'admin_ids': self.admin_ids,
            'poll_interval_minutes': self.poll_interval_minutes,
            'page_size': self.page_size,
            'timezone': self.timezone,
            'max_tags_per_mail': self.max_tags_per_mail,
            'max_summary_length': self.max_summary_length,
            'inbox_page_size': self.inbox_page_size,
            'data_dir': str(self._data_dir),
            'log_dir': str(self._log_dir),
            'ai_models': [
                {
                    'id': m.id,
                    'name': m.name,
                    'base_url': m.base_url,
                    'api_key': m.api_key,
                    'model_name': m.model_name,
                    'is_default': m.is_default,
                    'is_secondary': m.is_secondary,
                    'is_backup': m.is_backup,
                    'last_error': m.last_error,
                    'last_check': m.last_check
                }
                for m in self.ai_models
            ],
            'email_accounts': [
                {
                    'id': a.id,
                    'email': a.email,
                    'password_encrypted': a.password_encrypted,
                    'provider': a.provider,
                    'protocol': a.protocol,
                    'imap_host': a.imap_host,
                    'imap_port': a.imap_port,
                    'smtp_host': a.smtp_host,
                    'smtp_port': a.smtp_port,
                    'use_ssl': a.use_ssl,
                    'is_active': a.is_active,
                    'last_check': a.last_check,
                    'last_error': a.last_error
                }
                for a in self.email_accounts
            ],
            'prompts': {
                'classification': self.prompts.classification,
                'summary': self.prompts.summary,
                'translation': self.prompts.translation,
                'title_translation': self.prompts.title_translation,
                'auto_tags': self.prompts.auto_tags
            },
            'blacklist': [
                {
                    'id': i.id,
                    'type': i.type,
                    'pattern': i.pattern,
                    'reason': i.reason,
                    'added_time': i.added_time
                }
                for i in self.blacklist
            ],
            'whitelist': [
                {
                    'id': i.id,
                    'type': i.type,
                    'pattern': i.pattern,
                    'reason': i.reason,
                    'added_time': i.added_time
                }
                for i in self.whitelist
            ]
        }
        
        self._config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self._config_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    @property
    def data_dir(self) -> Path:
        return self._data_dir
    
    @property
    def log_dir(self) -> Path:
        return self._log_dir
    
    def is_admin(self, user_id: int) -> bool:
        """检查是否为管理员"""
        return user_id in self.admin_ids
    
    def get_default_ai_model(self) -> Optional[AIModel]:
        """获取默认AI模型"""
        for m in self.ai_models:
            if m.is_default:
                return m
        return self.ai_models[0] if self.ai_models else None
    
    def get_secondary_ai_model(self) -> Optional[AIModel]:
        """获取第二AI模型"""
        for m in self.ai_models:
            if m.is_secondary:
                return m
        return None
    
    def get_backup_ai_model(self) -> Optional[AIModel]:
        """获取备用AI模型"""
        for m in self.ai_models:
            if m.is_backup:
                return m
        return None

config = Config()