#!/usr/bin/env bash
# 首次安装依赖。需要 Python 3.12（或 3.10/3.11）与 Node 18+。
set -e
cd "$(dirname "$0")"

PY=python3.12
command -v $PY >/dev/null 2>&1 || PY=python3
echo "使用 $PY ($($PY --version))"

cd backend
if [ ! -d .venv ]; then $PY -m venv .venv; fi
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r backend/requirements.txt
echo "后端依赖就绪"

cd backend/engines/ziwei
npm install --no-audit --no-fund
echo "紫微 sidecar 依赖就绪"
cd ../../../..

cd frontend
npm install --no-audit --no-fund
echo "前端依赖就绪"

echo "安装完成，运行 ./start.sh"