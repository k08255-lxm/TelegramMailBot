"""主程序入口"""
import asyncio
import logging
from pathlib import Path

from telegram.ext import Application

from .config import config
from .database import db
from .services.ai_service import ai_service
from .services.poller import Poller
from .handlers import register_all_handlers

# 配置日志
def setup_logging():
    """配置日志"""
    log_dir = config.log_dir
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / 'bot.log'
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    # 降低第三方库日志级别
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('telegram').setLevel(logging.WARNING)

# 全局轮询器
poller_instance: Poller = None

async def post_init(application: Application):
    """应用初始化后的回调"""
    global poller_instance
    
    logging.info("正在初始化...")
    
    # 初始化数据库
    await db.init()
    logging.info("数据库初始化完成")
    
    # 启动轮询器
    poller_instance = Poller(application.bot)
    await poller_instance.start()
    logging.info("邮件轮询器已启动")
    
    logging.info("Bot 初始化完成")

async def post_shutdown(application: Application):
    """应用关闭时的回调"""
    global poller_instance
    
    logging.info("正在关闭...")
    
    # 停止轮询器
    if poller_instance:
        await poller_instance.stop()
        logging.info("邮件轮询器已停止")
    
    # 关闭 AI 服务
    await ai_service.close()
    
    # 关闭数据库
    await db.close()
    logging.info("数据库连接已关闭")
    
    logging.info("Bot 已关闭")

def main():
    """主函数"""
    # 检查配置
    if not config.bot_token:
        print("错误：未配置 Bot Token")
        print("请编辑配置文件或运行安装脚本")
        return
    
    if not config.admin_ids:
        print("错误：未配置管理员 ID")
        print("请编辑配置文件或运行安装脚本")
        return
    
    # 配置日志
    setup_logging()
    logging.info("Telegram 邮件 Bot 启动中...")
    
    # 创建应用
    application = (
        Application.builder()
        .token(config.bot_token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )
    
    # 注册处理器
    register_all_handlers(application)
    logging.info("处理器注册完成")
    
    # 运行
    logging.info("Bot 开始运行")
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()