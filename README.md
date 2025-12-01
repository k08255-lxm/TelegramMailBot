# Telegram Mail Bot 📬

[![Docker Build](https://github.com/k08255-lxm/TelegramMailBot/actions/workflows/docker-build.yml/badge.svg)](https://github.com/k08255-lxm/TelegramMailBot/actions/workflows/docker-build.yml)
[![Tests](https://github.com/k08255-lxm/TelegramMailBot/actions/workflows/test.yml/badge.svg)](https://github.com/k08255-lxm/TelegramMailBot/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

在 Telegram 中收取、浏览、回复邮件，支持多邮箱账户和 AI 辅助功能。

[English](#english) | [中文](#中文)

---

## 中文

### ✨ 功能特性

- 📥 **收件箱管理** - 按重要级、邮箱、标签查看邮件
- ✉️ **发送邮件** - 支持多账户发件和快速回复
- 🤖 **AI 辅助** - 自动分类、摘要、翻译、智能标签
- 📧 **多邮箱支持** - 支持 Gmail、Outlook、QQ、163 等主流邮箱
- 🔔 **实时推送** - 新邮件自动推送通知
- 🏷 **智能标签** - AI 自动生成主题标签
- 📝 **黑白名单** - 灵活的邮件过滤规则
- 🐳 **Docker 支持** - 一键部署，开箱即用

### 📧 支持的邮箱服务商

| 服务商 | IMAP | SMTP | 备注 |
|--------|------|------|------|
| Gmail | ✅ | ✅ | 需要应用专用密码 |
| Outlook / Hotmail | ✅ | ✅ | 需要应用专用密码 |
| Microsoft 365 | ✅ | ✅ | 企业账户可能需要管理员授权 |
| QQ 邮箱 | ✅ | ✅ | 需要授权码 |
| 网易 163/126 | ✅ | ✅ | 需要授权码 |
| Yahoo Mail | ✅ | ✅ | 需要应用专用密码 |
| iCloud | ✅ | ✅ | 需要应用专用密码 |
| 自定义服务器 | ✅ | ✅ | 支持任意 IMAP/SMTP |

### 🚀 快速开始

#### 方式一：Docker 部署（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/k08255-lxm/TelegramMailBot.git
cd TelegramMailBot

# 2. 复制并编辑配置文件
cp config.example.json config.json
nano config.json  # 填入 Bot Token 和管理员 ID

# 3. 启动容器
docker-compose up -d

# 查看日志
docker-compose logs -f
```

#### 方式二：Docker 一行命令

```bash
docker run -d \
  --name telegram-mail-bot \
  --restart always \
  -e BOT_TOKEN="your_bot_token" \
  -e ADMIN_IDS="123456789" \
  -v telegram-mail-bot-data:/app/data \
  ghcr.io/k08255-lxm/telegrammailbot:latest
```

#### 方式三：手动安装

```bash
# 1. 克隆仓库
git clone https://github.com/k08255-lxm/TelegramMailBot.git
cd TelegramMailBot

# 2. 运行安装脚本
chmod +x install.sh
sudo ./install.sh
```

####⚙️ 配置说明

**环境变量配置（Docker）**
| 变量名              | 必填 | 说明                         | 默认值         |
|---------------------|------|------------------------------|----------------|
| BOT_TOKEN           | ✅    | Telegram Bot Token           | -              |
| ADMIN_IDS           | ✅    | 管理员 ID（多个用逗号分隔） | -              |
| POLL_INTERVAL       | ❌    | 邮件轮询间隔（分钟）         | 10             |
| PAGE_SIZE           | ❌    | 列表分页大小                 | 8              |
| TIMEZONE            | ❌    | 时区                         | Asia/Shanghai  |
| MAX_TAGS            | ❌    | 每封邮件最大标签数           | 5              |
| MAX_SUMMARY_LENGTH  | ❌    | 摘要最大长度                 | 200            |

**配置文件（config.json）**
```json
{
  "bot_token": "YOUR_BOT_TOKEN",
  "admin_ids": [123456789],
  "poll_interval_minutes": 10,
  "page_size": 8,
  "timezone": "Asia/Shanghai",
  "max_tags_per_mail": 5,
  "max_summary_length": 200
}
```

### Bot 命令

| 命令            | 说明                         |
|-----------------|------------------------------|
| /start          | 打开主菜单                   |
| /menu           | 打开主菜单                   |
| /help           | 显示帮助信息                 |
| /reply <内容>   | 回复邮件（需回复邮件消息）   |


### 🔧服务管理

#### Docker
```bash
# 启动
docker-compose up -d

# 停止
docker-compose down

# 重启
docker-compose restart

# 查看日志
docker-compose logs -f

# 更新
docker-compose pull
docker-compose up -d
```

#### Systemd（手动安装）
```bash
# 启动
sudo systemctl start telegram-mail-bot

# 停止
sudo systemctl stop telegram-mail-bot

# 重启
sudo systemctl restart telegram-mail-bot

# 查看状态
sudo systemctl status telegram-mail-bot

# 查看日志
sudo journalctl -u telegram-mail-bot -f
```
