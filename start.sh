#!/usr/bin/env bash
# 起三个服务。默认 PAYWALL_BYPASS=true（测试全放开）。
# 恢复付费墙：把下面 PAYWALL_BYPASS=true 改成 false 再运行。
cd "$(dirname "$0")"
mkdir -p run

stop() {
  for f in run/*.pid; do [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null; rm -f "$f"; done
  pkill -f "uvicorn backend.api.main:app" 2>/dev/null
  pkill -f "engines/ziwei/sidecar.js" 2>/dev/null
  pkill -f "vite.*5176" 2>/dev/null
}
case "$1" in
  stop) stop; echo "已停止"; exit 0 ;;
  restart) stop; sleep 1 ;;
esac

export PAYWALL_BYPASS=true   # 测试模式；改 false 恢复付费墙

setsid nohup node backend/backend/engines/ziwei/sidecar.js > run/sidecar.log 2>&1 & echo $! > run/sidecar.pid
setsid nohup bash -c 'cd backend && exec .venv/bin/python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000' > run/api.log 2>&1 & echo $! > run/api.pid
setsid nohup npm --prefix frontend run dev -- --host 0.0.0.0 --port 5176 > run/web.log 2>&1 & echo $! > run/web.pid

echo "已启动。前端 http://127.0.0.1:5176  API :8000  sidecar :8791"
echo "停止：./start.sh stop"