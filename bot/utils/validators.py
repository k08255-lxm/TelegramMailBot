"""验证工具"""
import re
from typing import Tuple, Optional

def validate_email(email: str) -> Tuple[bool, str]:
    """
    验证邮箱地址格式
    
    Returns:
        (是否有效, 错误信息)
    """
    if not email:
        return False, "邮箱地址不能为空"
    
    email = email.strip().lower()
    
    # 基本格式检查
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "邮箱地址格式不正确"
    
    # 长度检查
    if len(email) > 254:
        return False, "邮箱地址过长"
    
    local_part = email.split('@')[0]
    if len(local_part) > 64:
        return False, "邮箱用户名部分过长"
    
    return True, ""

def validate_url(url: str) -> Tuple[bool, str]:
    """
    验证 URL 格式
    
    Returns:
        (是否有效, 错误信息)
    """
    if not url:
        return False, "URL 不能为空"
    
    url = url.strip()
    
    # 基本格式检查
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    if not re.match(pattern, url, re.IGNORECASE):
        return False, "URL 格式不正确，需以 http:// 或 https:// 开头"
    
    return True, ""

def validate_telegram_id(user_id: str) -> Tuple[bool, int, str]:
    """
    验证 Telegram 用户 ID
    
    Returns:
        (是否有效, 用户ID数值, 错误信息)
    """
    if not user_id:
        return False, 0, "用户 ID 不能为空"
    
    user_id = user_id.strip()
    
    try:
        uid = int(user_id)
        if uid <= 0:
            return False, 0, "用户 ID 必须为正整数"
        return True, uid, ""
    except ValueError:
        return False, 0, "用户 ID 必须为数字"

def validate_port(port: str) -> Tuple[bool, int, str]:
    """
    验证端口号
    
    Returns:
        (是否有效, 端口数值, 错误信息)
    """
    if not port:
        return False, 0, "端口不能为空"
    
    try:
        p = int(port.strip())
        if p < 1 or p > 65535:
            return False, 0, "端口必须在 1-65535 之间"
        return True, p, ""
    except ValueError:
        return False, 0, "端口必须为数字"

def validate_positive_int(value: str, name: str = "数值") -> Tuple[bool, int, str]:
    """
    验证正整数
    
    Returns:
        (是否有效, 数值, 错误信息)
    """
    if not value:
        return False, 0, f"{name}不能为空"
    
    try:
        v = int(value.strip())
        if v <= 0:
            return False, 0, f"{name}必须为正整数"
        return True, v, ""
    except ValueError:
        return False, 0, f"{name}必须为数字"

def sanitize_filename(filename: str) -> str:
    """清理文件名，移除不安全字符"""
    # 移除或替换不安全字符
    unsafe_chars = '<>:"/\\|?*'
    for char in unsafe_chars:
        filename = filename.replace(char, '_')
    
    # 移除控制字符
    filename = ''.join(c for c in filename if ord(c) >= 32)
    
    # 限制长度
    if len(filename) > 200:
        filename = filename[:200]
    
    return filename.strip() or "unnamed"

def extract_domain(email: str) -> str:
    """从邮箱地址提取域名"""
    if '@' in email:
        return email.split('@')[-1].lower()
    return email.lower()

def is_chinese(text: str) -> bool:
    """检查文本是否主要为中文"""
    if not text:
        return False
    
    chinese_count = 0
    total_count = 0
    
    for char in text:
        if '\u4e00' <= char <= '\u9fff':
            chinese_count += 1
        if char.strip():
            total_count += 1
    
    if total_count == 0:
        return False
    
    return chinese_count / total_count > 0.3