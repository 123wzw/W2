@echo off
echo ========================================
echo 启动后端服务
echo ========================================
cd backend
if not exist "venv" (
    echo 创建虚拟环境...
    python -m venv venv
)
echo 激活虚拟环境...
call venv\Scripts\activate
echo 安装依赖...
pip install -r requirements.txt
echo 启动后端服务...
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pause
