"""AI 服务模块"""
import aiohttp
import json
import asyncio
from typing import Optional, Tuple, List
from datetime import datetime

from ..config import config, AIModel

class AIService:
    """AI 服务类"""
    
    def __init__(self):
        self._session: Optional[aiohttp.ClientSession] = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """获取 HTTP 会话"""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=60)
            )
        return self._session
    
    async def close(self):
        """关闭会话"""
        if self._session and not self._session.closed:
            await self._session.close()
    
    async def _call_api(
        self,
        model: AIModel,
        messages: List[dict],
        max_tokens: int = 1000
    ) -> Tuple[bool, str]:
        """
        调用 AI API
        
        Returns:
            (成功, 响应内容或错误信息)
        """
        try:
            session = await self._get_session()
            
            # 构建请求 URL
            base_url = model.base_url.rstrip('/')
            if not base_url.endswith('/v1'):
                base_url += '/v1'
            url = f"{base_url}/chat/completions"
            
            headers = {
                "Authorization": f"Bearer {model.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": model.model_name,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": 0.7
            }
            
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    return False, f"API 错误 ({resp.status}): {error_text[:200]}"
                
                data = await resp.json()
                
                if "choices" not in data or not data["choices"]:
                    return False, "API 返回格式错误"
                
                content = data["choices"][0].get("message", {}).get("content", "")
                return True, content.strip()
                
        except asyncio.TimeoutError:
            return False, "API 请求超时"
        except aiohttp.ClientError as e:
            return False, f"网络错误: {str(e)}"
        except Exception as e:
            return False, f"未知错误: {str(e)}"
    
    async def _call_with_fallback(
        self,
        messages: List[dict],
        max_tokens: int = 1000
    ) -> Tuple[bool, str]:
        """带降级的 API 调用"""
        # 尝试默认模型
        model = config.get_default_ai_model()
        if model:
            success, result = await self._call_api(model, messages, max_tokens)
            if success:
                return True, result
            model.last_error = result
            model.last_check = datetime.now().isoformat()
        
        # 尝试第二模型
        model = config.get_secondary_ai_model()
        if model:
            success, result = await self._call_api(model, messages, max_tokens)
            if success:
                return True, result
            model.last_error = result
            model.last_check = datetime.now().isoformat()
        
        # 尝试备用模型
        model = config.get_backup_ai_model()
        if model:
            success, result = await self._call_api(model, messages, max_tokens)
            if success:
                return True, result
            model.last_error = result
            model.last_check = datetime.now().isoformat()
        
        return False, "所有 AI 模型均不可用"
    
    async def classify_email(self, subject: str, body: str) -> str:
        """
        分类邮件
        
        Returns:
            'important' 或 'spam'
        """
        messages = [
            {"role": "system", "content": config.prompts.classification},
            {"role": "user", "content": f"标题：{subject}\n\n正文：{body[:2000]}"}
        ]
        
        success, result = await self._call_with_fallback(messages, 50)
        
        if success:
            result_lower = result.lower()
            if "重要" in result or "important" in result_lower:
                return "important"
        
        return "spam"
    
    async def summarize_email(self, subject: str, body: str) -> str:
        """生成邮件摘要"""
        messages = [
            {"role": "system", "content": config.prompts.summary},
            {"role": "user", "content": f"标题：{subject}\n\n正文：{body[:3000]}"}
        ]
        
        success, result = await self._call_with_fallback(messages, 200)
        
        if success:
            return result[:config.max_summary_length]
        
        return ""
    
    async def translate_content(self, content: str) -> str:
        """翻译邮件内容"""
        if not content:
            return ""
        
        messages = [
            {"role": "system", "content": config.prompts.translation},
            {"role": "user", "content": content[:4000]}
        ]
        
        success, result = await self._call_with_fallback(messages, 2000)
        
        return result if success else ""
    
    async def translate_title(self, title: str) -> str:
        """翻译邮件标题"""
        if not title:
            return ""
        
        messages = [
            {"role": "system", "content": config.prompts.title_translation},
            {"role": "user", "content": title}
        ]
        
        success, result = await self._call_with_fallback(messages, 100)
        
        return result if success else ""
    
    async def generate_tags(self, subject: str, body: str) -> List[str]:
        """生成自动标签"""
        messages = [
            {"role": "system", "content": config.prompts.auto_tags},
            {"role": "user", "content": f"标题：{subject}\n\n正文：{body[:2000]}"}
        ]
        
        success, result = await self._call_with_fallback(messages, 100)
        
        if success:
            # 提取 #标签
            import re
            tags = re.findall(r'#[\w\u4e00-\u9fff]+', result)
            return tags[:config.max_tags_per_mail]
        
        return []
    
    async def check_model(self, model: AIModel) -> Tuple[bool, str]:
        """检查模型可用性"""
        messages = [
            {"role": "user", "content": "Hello, please respond with 'OK'."}
        ]
        
        success, result = await self._call_api(model, messages, 10)
        
        model.last_check = datetime.now().isoformat()
        if success:
            model.last_error = None
            return True, "模型可用"
        else:
            model.last_error = result
            return False, result
    
    async def scan_models(self, base_url: str, api_key: str) -> Tuple[bool, List[str]]:
        """扫描可用模型列表"""
        try:
            session = await self._get_session()
            
            url = base_url.rstrip('/')
            if not url.endswith('/v1'):
                url += '/v1'
            url += '/models'
            
            headers = {
                "Authorization": f"Bearer {api_key}"
            }
            
            async with session.get(url, headers=headers) as resp:
                if resp.status != 200:
                    return False, []
                
                data = await resp.json()
                
                if "data" in data:
                    models = [m.get("id", "") for m in data["data"] if m.get("id")]
                    return True, models
                
                return False, []
                
        except Exception as e:
            return False, []

# 全局 AI 服务实例
ai_service = AIService()