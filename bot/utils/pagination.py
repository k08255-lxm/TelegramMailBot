"""分页工具"""
from typing import List, Any, Tuple, Optional
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from ..config import config

def paginate(
    items: List[Any],
    page: int = 0,
    page_size: int = None
) -> Tuple[List[Any], int, int]:
    """
    分页处理
    
    Returns:
        (当前页项目, 总页数, 当前页码)
    """
    if page_size is None:
        page_size = config.page_size
    
    total = len(items)
    total_pages = max(1, (total + page_size - 1) // page_size)
    page = max(0, min(page, total_pages - 1))
    
    start = page * page_size
    end = start + page_size
    
    return items[start:end], total_pages, page

def create_pagination_keyboard(
    items: List[Tuple[str, str]],  # [(button_text, callback_data), ...]
    page: int,
    total_pages: int,
    callback_prefix: str,
    back_callback: str = "back",
    extra_buttons: List[List[InlineKeyboardButton]] = None
) -> InlineKeyboardMarkup:
    """
    创建带分页的键盘
    
    Args:
        items: 当前页的按钮列表 [(文本, 回调数据), ...]
        page: 当前页码
        total_pages: 总页数
        callback_prefix: 分页回调前缀
        back_callback: 返回按钮回调
        extra_buttons: 额外的按钮行
    """
    keyboard = []
    
    # 添加项目按钮（每行一个）
    for text, callback_data in items:
        keyboard.append([InlineKeyboardButton(text, callback_data=callback_data)])
    
    # 添加分页按钮
    if total_pages > 1:
        nav_row = []
        
        if page > 0:
            nav_row.append(InlineKeyboardButton(
                "⬅️ 上一页",
                callback_data=f"{callback_prefix}_page_{page - 1}"
            ))
        
        nav_row.append(InlineKeyboardButton(
            f"📄 {page + 1}/{total_pages}",
            callback_data="noop"
        ))
        
        if page < total_pages - 1:
            nav_row.append(InlineKeyboardButton(
                "下一页 ➡️",
                callback_data=f"{callback_prefix}_page_{page + 1}"
            ))
        
        keyboard.append(nav_row)
    
    # 添加额外按钮
    if extra_buttons:
        keyboard.extend(extra_buttons)
    
    # 添加返回按钮
    keyboard.append([InlineKeyboardButton("🔙 返回", callback_data=back_callback)])
    
    return InlineKeyboardMarkup(keyboard)

def create_simple_keyboard(
    buttons: List[List[Tuple[str, str]]],  # [[(text, callback), ...], ...]
    back_callback: str = None
) -> InlineKeyboardMarkup:
    """
    创建简单键盘
    
    Args:
        buttons: 按钮布局 [[(文本, 回调), ...], ...]
        back_callback: 返回按钮回调（可选）
    """
    keyboard = []
    
    for row in buttons:
        keyboard_row = []
        for text, callback_data in row:
            keyboard_row.append(InlineKeyboardButton(text, callback_data=callback_data))
        keyboard.append(keyboard_row)
    
    if back_callback:
        keyboard.append([InlineKeyboardButton("🔙 返回", callback_data=back_callback)])
    
    return InlineKeyboardMarkup(keyboard)

def create_confirm_keyboard(
    confirm_callback: str,
    cancel_callback: str,
    confirm_text: str = "✅ 确认",
    cancel_text: str = "❌ 取消"
) -> InlineKeyboardMarkup:
    """创建确认/取消键盘"""
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(confirm_text, callback_data=confirm_callback),
            InlineKeyboardButton(cancel_text, callback_data=cancel_callback)
        ]
    ])

def create_back_keyboard(back_callback: str = "back") -> InlineKeyboardMarkup:
    """创建仅有返回按钮的键盘"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 返回", callback_data=back_callback)]
    ])