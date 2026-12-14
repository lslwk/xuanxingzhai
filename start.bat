@echo off
rem 起三个服务。默认 PAYWALL_BYPASS=true（测试全放开）。
rem 恢复付费墙：把下面 set PAYWALL_BYPASS=true 改成 false 再运行。
cd /d "%~dp0"
if not exist run mkdir run

set PAYWALL_BYPASS=true

start "" /B cmd /c "node backend\backend\engines\ziwei\sidecar.js > run\sidecar.log 2>&1"
start "" /B cmd /c "cd backend && .venv\Scripts\python.exe -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 > ..\run\api.log 2>&1"
start "" /B cmd /c "cd frontend && npm run dev -- --host 0.0.0.0 --port 5176 > ..\run\web.log 2>&1"

echo 已启动。前端 http://127.0.0.1:5176  API :8000  sidecar :8791
echo 停止：任务管理器结束 node / python 进程，或关闭对应窗口