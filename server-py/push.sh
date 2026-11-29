#!/bin/bash
set -euo pipefail

# --- 配置区 ---
SERVER_USER="root"
SERVER_IP="47.93.86.248"
REMOTE_PATH="/home/python/wyjqwy"
LOCAL_DIR="$(cd "$(dirname "$0")" && pwd)"
# --------------

echo "--- 1. 同步 server-py 代码 ---"
rsync -avz --delete \
  --exclude '.venv' \
  --exclude '__pycache__' \
  --exclude '.env' \
  --exclude '*.pyc' \
  "$LOCAL_DIR/" "$SERVER_USER@$SERVER_IP:$REMOTE_PATH/"

echo "--- 2. 远程安装依赖并重启 ---"
ssh "$SERVER_USER@$SERVER_IP" "bash $REMOTE_PATH/start.sh restart"

echo "--- 全部搞定！ ---"
