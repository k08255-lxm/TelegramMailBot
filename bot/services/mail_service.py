"""邮件服务模块"""
import imaplib
import smtplib
import email
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
from email.utils import parseaddr, parsedate_to_datetime
import asyncio
from typing import List, Tuple, Optional, Dict, Any
from datetime import datetime
import uuid
import ssl
import re

from ..config import config, EmailAccount
from ..database import db, Email
from ..utils import is_chinese, extract_domain

class MailService:
    """邮件服务类"""
    
    def __init__(self):
        pass
    
    def _decode_header_value(self, value: str) -> str:
        """解码邮件头"""
        if not value:
            return ""
        
        try:
            decoded_parts = decode_header(value)
            result = []
            for part, charset in decoded_parts:
                if isinstance(part, bytes):
                    charset = charset or 'utf-8'
                    try:
                        result.append(part.decode(charset, errors='replace'))
                    except:
                        result.append(part.decode('utf-8', errors='replace'))
                else:
                    result.append(str(part))
            return ''.join(result)
        except:
            return str(value)
    
    def _get_email_body(self, msg: email.message.Message) -> Tuple[str, str]:
        """
        提取邮件正文
        
        Returns:
            (纯文本, HTML)
        """
        text_body = ""
        html_body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition", ""))
                
                if "attachment" in content_disposition:
                    continue
                
                try:
                    payload = part.get_payload(decode=True)
                    if payload:
                        charset = part.get_content_charset() or 'utf-8'
                        try:
                            decoded = payload.decode(charset, errors='replace')
                        except:
                            decoded = payload.decode('utf-8', errors='replace')
                        
                        if content_type == "text/plain" and not text_body:
                            text_body = decoded
                        elif content_type == "text/html" and not html_body:
                            html_body = decoded
                except:
                    pass
        else:
            content_type = msg.get_content_type()
            try:
                payload = msg.get_payload(decode=True)
                if payload:
                    charset = msg.get_content_charset() or 'utf-8'
                    try:
                        decoded = payload.decode(charset, errors='replace')
                    except:
                        decoded = payload.decode('utf-8', errors='replace')
                    
                    if content_type == "text/plain":
                        text_body = decoded
                    elif content_type == "text/html":
                        html_body = decoded
            except:
                pass
        
        # 如果只有 HTML，尝试提取纯文本
        if not text_body and html_body:
            text_body = self._html_to_text(html_body)
        
        return text_body, html_body
    
    def _html_to_text(self, html: str) -> str:
        """简单的 HTML 转纯文本"""
        # 移除 script 和 style
        text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
        
        # 替换常见标签
        text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'<p[^>]*>', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'</p>', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'<div[^>]*>', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'</div>', '', text, flags=re.IGNORECASE)
        
        # 移除所有其他标签
        text = re.sub(r'<[^>]+>', '', text)
        
        # 解码 HTML 实体
        import html as html_module
        text = html_module.unescape(text)
        
        # 清理多余空白
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        
        return text.strip()
    
    async def test_connection(
        self, 
        account: EmailAccount
    ) -> Tuple[bool, bool, str]:
        """
        测试邮箱连接
        
        Returns:
            (IMAP成功, SMTP成功, 错误信息)
        """
        imap_ok = False
        smtp_ok = False
        error_msg = ""
        
        # 解密密码
        try:
            password = config.decrypt(account.password_encrypted)
        except:
            return False, False, "密码解密失败"
        
        # 在线程池中执行同步操作
        loop = asyncio.get_event_loop()
        
        # 测试 IMAP
        def test_imap():
            nonlocal imap_ok, error_msg
            try:
                if account.use_ssl:
                    imap = imaplib.IMAP4_SSL(account.imap_host, account.imap_port, timeout=30)
                else:
                    imap = imaplib.IMAP4(account.imap_host, account.imap_port, timeout=30)
                
                imap.login(account.email, password)
                imap.logout()
                imap_ok = True
            except imaplib.IMAP4.error as e:
                error_msg = f"IMAP 登录失败: {str(e)}"
            except Exception as e:
                error_msg = f"IMAP 连接失败: {str(e)}"
        
        await loop.run_in_executor(None, test_imap)
        
        # 测试 SMTP
        def test_smtp():
            nonlocal smtp_ok, error_msg
            try:
                if account.smtp_port == 465:
                    smtp = smtplib.SMTP_SSL(account.smtp_host, account.smtp_port, timeout=30)
                else:
                    smtp = smtplib.SMTP(account.smtp_host, account.smtp_port, timeout=30)
                    smtp.starttls()
                
                smtp.login(account.email, password)
                smtp.quit()
                smtp_ok = True
            except smtplib.SMTPAuthenticationError as e:
                if not error_msg:
                    error_msg = f"SMTP 认证失败: {str(e)}"
            except Exception as e:
                if not error_msg:
                    error_msg = f"SMTP 连接失败: {str(e)}"
        
        await loop.run_in_executor(None, test_smtp)
        
        if imap_ok and smtp_ok:
            error_msg = ""
        
        return imap_ok, smtp_ok, error_msg
    
    async def fetch_new_emails(
        self, 
        account: EmailAccount,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        获取新邮件
        
        Returns:
            邮件列表 [{message_id, from, to, subject, body_text, body_html, date}, ...]
        """
        try:
            password = config.decrypt(account.password_encrypted)
        except:
            return []
        
        loop = asyncio.get_event_loop()
        
        def fetch():
            emails = []
            try:
                if account.use_ssl:
                    imap = imaplib.IMAP4_SSL(account.imap_host, account.imap_port, timeout=60)
                else:
                    imap = imaplib.IMAP4(account.imap_host, account.imap_port, timeout=60)
                
                imap.login(account.email, password)
                imap.select('INBOX')
                
                # 搜索邮件
                status, messages = imap.search(None, 'ALL')
                if status != 'OK':
                    imap.logout()
                    return []
                
                message_ids = messages[0].split()
                
                # 获取最新的邮件
                message_ids = message_ids[-limit:] if len(message_ids) > limit else message_ids
                
                for msg_id in reversed(message_ids):
                    try:
                        status, msg_data = imap.fetch(msg_id, '(RFC822)')
                        if status != 'OK':
                            continue
                        
                        raw_email = msg_data[0][1]
                        msg = email.message_from_bytes(raw_email)
                        
                        # 获取 Message-ID
                        message_id = msg.get('Message-ID', '')
                        if not message_id:
                            message_id = f"{account.id}_{msg_id.decode()}"
                        
                        # 解析邮件
                        from_addr = self._decode_header_value(msg.get('From', ''))
                        to_addr = self._decode_header_value(msg.get('To', ''))
                        subject = self._decode_header_value(msg.get('Subject', ''))
                        
                        # 获取日期
                        date_str = msg.get('Date', '')
                        try:
                            date_obj = parsedate_to_datetime(date_str)
                            received_time = date_obj.isoformat()
                        except:
                            received_time = datetime.now().isoformat()
                        
                        # 获取正文
                        body_text, body_html = self._get_email_body(msg)
                        
                        emails.append({
                            'message_id': message_id,
                            'from_addr': from_addr,
                            'to_addr': to_addr,
                            'subject': subject,
                            'body_text': body_text,
                            'body_html': body_html,
                            'received_time': received_time
                        })
                        
                    except Exception as e:
                        print(f"解析邮件失败: {e}")
                        continue
                
                imap.logout()
                
            except Exception as e:
                print(f"获取邮件失败: {e}")
            
            return emails
        
        # 在线程池中执行
        emails = await loop.run_in_executor(None, fetch)
        
        # 过滤已存在的邮件
        new_emails = []
        for mail in emails:
            if not await db.email_exists(account.id, mail['message_id']):
                new_emails.append(mail)
        
        return new_emails
    
    async def send_email(
        self,
        account: EmailAccount,
        to_addr: str,
        subject: str,
        body: str,
        reply_to_message_id: str = None
    ) -> Tuple[bool, str]:
        """
        发送邮件
        
        Returns:
            (成功, 错误信息)
        """
        try:
            password = config.decrypt(account.password_encrypted)
        except:
            return False, "密码解密失败"
        
        loop = asyncio.get_event_loop()
        
        def send():
            try:
                # 创建邮件
                msg = MIMEMultipart('alternative')
                msg['From'] = account.email
                msg['To'] = to_addr
                msg['Subject'] = subject
                
                if reply_to_message_id:
                    msg['In-Reply-To'] = reply_to_message_id
                    msg['References'] = reply_to_message_id
                
                # 添加纯文本正文
                text_part = MIMEText(body, 'plain', 'utf-8')
                msg.attach(text_part)
                
                # 发送
                if account.smtp_port == 465:
                    smtp = smtplib.SMTP_SSL(account.smtp_host, account.smtp_port, timeout=30)
                else:
                    smtp = smtplib.SMTP(account.smtp_host, account.smtp_port, timeout=30)
                    smtp.starttls()
                
                smtp.login(account.email, password)
                smtp.sendmail(account.email, [to_addr], msg.as_string())
                smtp.quit()
                
                return True, ""
                
            except smtplib.SMTPRecipientsRefused as e:
                return False, f"收件人地址被拒绝: {str(e)}"
            except smtplib.SMTPAuthenticationError as e:
                return False, f"SMTP 认证失败: {str(e)}"
            except smtplib.SMTPException as e:
                return False, f"SMTP 错误: {str(e)}"
            except Exception as e:
                return False, f"发送失败: {str(e)}"
        
        return await loop.run_in_executor(None, send)
    
    def check_blacklist(self, from_addr: str) -> bool:
        """
        检查发件人是否在黑名单中
        
        Returns:
            True 表示在黑名单中
        """
        from_lower = from_addr.lower()
        from_domain = extract_domain(from_addr)
        
        for item in config.blacklist:
            pattern = item.pattern.lower()
            if '@' in pattern:
                # 完整邮箱匹配
                if pattern in from_lower:
                    return True
            else:
                # 域名匹配
                if from_domain.endswith(pattern):
                    return True
        
        return False
    
    def check_whitelist(self, from_addr: str) -> bool:
        """
        检查发件人是否在白名单中
        
        Returns:
            True 表示在白名单中
        """
        from_lower = from_addr.lower()
        from_domain = extract_domain(from_addr)
        
        for item in config.whitelist:
            pattern = item.pattern.lower()
            if '@' in pattern:
                # 完整邮箱匹配
                if pattern in from_lower:
                    return True
            else:
                # 域名匹配
                if from_domain.endswith(pattern):
                    return True
        
        return False

# 全局邮件服务实例
mail_service = MailService()