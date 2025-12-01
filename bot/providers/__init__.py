"""邮箱服务商模块"""
from .presets import (
    PROVIDERS,
    get_provider_list,
    get_provider,
    get_provider_guide,
    guess_provider_by_email
)

__all__ = [
    'PROVIDERS',
    'get_provider_list',
    'get_provider',
    'get_provider_guide',
    'guess_provider_by_email'
]