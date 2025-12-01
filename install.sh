#!/bin/bash

#===============================================================================
# Telegram 邮件 Bot 一键安装脚本
# 
# 功能：
# - 检查系统环境与依赖
# - 交互式收集配置信息
# - 解压安装到固定路径
# - 注册 systemd 服务
# - 启动运行
#
# 用法：
# - 安装：sudo ./install.sh
# - 卸载：sudo ./install.sh --uninstall
#===============================================================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 安装路径
INSTALL_DIR="/opt/telegram-mail-bot"
SERVICE_NAME="telegram-mail-bot"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
CONFIG_FILE="${INSTALL_DIR}/config.json"

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查是否为 root 用户
check_root() {
    if [ "$EUID" -ne 0 ]; then
        print_error "请使用 root 权限运行此脚本"
        print_info "用法: sudo $0"
        exit 1
    fi
}

# 检查系统环境
check_system() {
    print_info "检查系统环境..."
    
    # 检查操作系统
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        print_info "操作系统: $OS"
    else
        print_warning "无法检测操作系统"
    fi
    
    # 检查 Python
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
        print_info "Python 版本: $PYTHON_VERSION"
        
        # 检查版本是否 >= 3.8
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)
        
        if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 8 ]); then
            print_error "Python 版本需要 >= 3.8"
            exit 1
        fi
    else
        print_error "未找到 Python3，请先安装"
        print_info "Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
        print_info "CentOS/RHEL: sudo yum install python3 python3-pip"
        exit 1
    fi
    
    # 检查 pip
    if ! command -v pip3 &> /dev/null; then
        print_warning "未找到 pip3，尝试安装..."
        if command -v apt &> /dev/null; then
            apt update && apt install -y python3-pip
        elif command -v yum &> /dev/null; then
            yum install -y python3-pip
        else
            print_error "无法自动安装 pip3，请手动安装"
            exit 1
        fi
    fi
    
    print_success "系统环境检查通过"
}

# 交互式收集配置
collect_config() {
    print_info "配置 Bot 参数..."
    echo ""
    
    # Bot Token
    while true; do
        read -p "请输入 Telegram Bot Token: " BOT_TOKEN
        if [ -n "$BOT_TOKEN" ]; then
            break
        fi
        print_error "Bot Token 不能为空"
    done
    
    # 管理员 ID
    while true; do
        read -p "请输入管理员 Telegram 用户 ID: " ADMIN_ID
        if [[ "$ADMIN_ID" =~ ^[0-9]+$ ]]; then
            break
        fi
        print_error "用户 ID 必须为数字"
    done
    
    # 轮询间隔
    read -p "邮件轮询间隔（分钟，默认 10）: " POLL_INTERVAL
    POLL_INTERVAL=${POLL_INTERVAL:-10}
    
    # 分页大小
    read -p "列表分页大小（默认 8）: " PAGE_SIZE
    PAGE_SIZE=${PAGE_SIZE:-8}
    
    # 时区
    read -p "时区（默认 Asia/Shanghai）: " TIMEZONE
    TIMEZONE=${TIMEZONE:-Asia/Shanghai}
    
    echo ""
    print_info "配置信息："
    echo "  Bot Token: ${BOT_TOKEN:0:10}..."
    echo "  管理员 ID: $ADMIN_ID"
    echo "  轮询间隔: $POLL_INTERVAL 分钟"
    echo "  分页大小: $PAGE_SIZE"
    echo "  时区: $TIMEZONE"
    echo ""
    
    read -p "确认以上配置？(y/n): " CONFIRM
    if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
        print_info "重新配置..."
        collect_config
    fi
}

# 安装程序
install_bot() {
    print_info "开始安装..."
    
    # 创建安装目录
    print_info "创建安装目录: $INSTALL_DIR"
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$INSTALL_DIR/data"
    mkdir -p "$INSTALL_DIR/logs"
    
    # 复制文件
    print_info "复制程序文件..."
    
    # 获取脚本所在目录
    SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    
    # 复制 bot 目录
    if [ -d "$SCRIPT_DIR/bot" ]; then
        cp -r "$SCRIPT_DIR/bot" "$INSTALL_DIR/"
    else
        print_error "未找到 bot 目录"
        exit 1
    fi
    
    # 复制 requirements.txt
    if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
        cp "$SCRIPT_DIR/requirements.txt" "$INSTALL_DIR/"
    else
        print_error "未找到 requirements.txt"
        exit 1
    fi
    
    # 创建配置文件
    print_info "创建配置文件..."
    cat > "$CONFIG_FILE" << EOF
{
    "bot_token": "$BOT_TOKEN",
    "admin_ids": [$ADMIN_ID],
    "poll_interval_minutes": $POLL_INTERVAL,
    "page_size": $PAGE_SIZE,
    "timezone": "$TIMEZONE",
    "max_tags_per_mail": 5,
    "max_summary_length": 200,
    "inbox_page_size": $PAGE_SIZE,
    "data_dir": "$INSTALL_DIR/data",
    "log_dir": "$INSTALL_DIR/logs",
    "ai_models": [],
    "email_accounts": [],
    "prompts": {},
    "blacklist": [],
    "whitelist": []
}
EOF
    
    # 设置权限
    chmod 600 "$CONFIG_FILE"
    
    # 创建虚拟环境
    print_info "创建 Python 虚拟环境..."
    python3 -m venv "$INSTALL_DIR/venv"
    
    # 安装依赖
    print_info "安装 Python 依赖..."
    "$INSTALL_DIR/venv/bin/pip" install --upgrade pip
    "$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt"
    
    print_success "程序安装完成"
}

# 创建 systemd 服务
create_service() {
    print_info "创建 systemd 服务..."
    
    cat > "$SERVICE_FILE" << EOF
[Unit]
Description=Telegram Mail Bot
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="CONFIG_PATH=$CONFIG_FILE"
ExecStart=$INSTALL_DIR/venv/bin/python -m bot.main
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    
    # 重新加载 systemd
    systemctl daemon-reload
    
    # 启用服务
    systemctl enable "$SERVICE_NAME"
    
    print_success "服务创建完成"
}

# 启动服务
start_service() {
    print_info "启动服务..."
    
    systemctl start "$SERVICE_NAME"
    
    # 等待几秒检查状态
    sleep 3
    
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        print_success "服务启动成功"
    else
        print_error "服务启动失败，请检查日志"
        print_info "查看日志: journalctl -u $SERVICE_NAME -f"
        exit 1
    fi
}

# 卸载
uninstall() {
    print_warning "即将卸载 Telegram 邮件 Bot"
    echo ""
    
    read -p "是否保留数据文件？(y/n): " KEEP_DATA
    
    echo ""
    read -p "确认卸载？(y/n): " CONFIRM
    if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
        print_info "取消卸载"
        exit 0
    fi
    
    # 停止服务
    print_info "停止服务..."
    systemctl stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl disable "$SERVICE_NAME" 2>/dev/null || true
    
    # 删除服务文件
    print_info "删除服务文件..."
    rm -f "$SERVICE_FILE"
    systemctl daemon-reload
    
    # 备份或删除数据
    if [ "$KEEP_DATA" = "y" ] || [ "$KEEP_DATA" = "Y" ]; then
        BACKUP_DIR="/root/telegram-mail-bot-backup-$(date +%Y%m%d%H%M%S)"
        print_info "备份数据到: $BACKUP_DIR"
        mkdir -p "$BACKUP_DIR"
        cp -r "$INSTALL_DIR/data" "$BACKUP_DIR/" 2>/dev/null || true
        cp "$CONFIG_FILE" "$BACKUP_DIR/" 2>/dev/null || true
        print_success "数据已备份"
    fi
    
    # 删除安装目录
    print_info "删除安装目录..."
    rm -rf "$INSTALL_DIR"
    
    print_success "卸载完成"
}

# 显示安装完成信息
show_complete_info() {
    echo ""
    echo "========================================"
    print_success "Telegram 邮件 Bot 安装完成！"
    echo "========================================"
    echo ""
    echo "安装目录: $INSTALL_DIR"
    echo "配置文件: $CONFIG_FILE"
    echo "日志目录: $INSTALL_DIR/logs"
    echo ""
    echo "服务管理命令："
    echo "  启动: sudo systemctl start $SERVICE_NAME"
    echo "  停止: sudo systemctl stop $SERVICE_NAME"
    echo "  重启: sudo systemctl restart $SERVICE_NAME"
    echo "  状态: sudo systemctl status $SERVICE_NAME"
    echo "  日志: sudo journalctl -u $SERVICE_NAME -f"
    echo ""
    echo "下一步："
    echo "  1. 在 Telegram 中找到您的 Bot"
    echo "  2. 发送 /start 开始使用"
    echo "  3. 进入「设置」配置 AI 模型"
    echo "  4. 进入「管理账户」添加邮箱"
    echo ""
    echo "卸载命令: sudo $0 --uninstall"
    echo ""
}

# 主函数
main() {
    echo ""
    echo "========================================"
    echo "  Telegram 邮件 Bot 安装脚本"
    echo "========================================"
    echo ""
    
    # 检查参数
    if [ "$1" = "--uninstall" ] || [ "$1" = "-u" ]; then
        check_root
        uninstall
        exit 0
    fi
    
    # 检查是否已安装
    if [ -d "$INSTALL_DIR" ] && [ -f "$CONFIG_FILE" ]; then
        print_warning "检测到已有安装"
        read -p "是否覆盖安装？(y/n): " OVERWRITE
        if [ "$OVERWRITE" != "y" ] && [ "$OVERWRITE" != "Y" ]; then
            print_info "取消安装"
            exit 0
        fi
        
        # 停止现有服务
        systemctl stop "$SERVICE_NAME" 2>/dev/null || true
    fi
    
    check_root
    check_system
    collect_config
    install_bot
    create_service
    start_service
    show_complete_info
}

# 运行主函数
main "$@"