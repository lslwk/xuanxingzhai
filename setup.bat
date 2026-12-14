@echo off
rem 首次安装依赖。需要 Python 3.12（或 3.10/3.11）与 Node 18+。
cd /d "%~dp0"

where py >nul 2>&1 && (set PY=py -3.12) || (set PY=python)
echo 使用 %PY%

cd backend
if not exist .venv ( %PY% -m venv .venv )
.venv\Scripts\pip install -q --upgrade pip
.venv\Scripts\pip install -q -r backend\requirements.txt
echo 后端依赖就绪

cd backend\engines\ziwei
call npm install --no-audit --no-fund
echo 紫微 sidecar 依赖就绪
cd ..\..\..\..

cd frontend
call npm install --no-audit --no-fund
echo 前端依赖就绪

echo 安装完成，运行 start.bat