"""处理器模块"""
from .start import register_start_handlers
from .inbox import register_inbox_handlers
from .compose import register_compose_handlers
from .accounts import register_account_handlers
from .stats import register_stats_handlers
from .settings import register_settings_handlers
from .help import register_help_handlers

def register_all_handlers(application):
    """注册所有处理器"""
    register_start_handlers(application)
    register_inbox_handlers(application)
    register_compose_handlers(application)
    register_account_handlers(application)
    register_stats_handlers(application)
    register_settings_handlers(application)
    register_help_handlers(application)

__all__ = ['register_all_handlers']