"""服务模块"""
from .ai_service import ai_service, AIService
from .mail_service import mail_service, MailService
from .poller import poller, Poller

__all__ = [
    'ai_service',
    'AIService',
    'mail_service',
    'MailService',
    'poller',
    'Poller'
]