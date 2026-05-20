@echo off
echo ========================================
echo 启动前端服务
echo ========================================
cd frontend
echo 安装依赖...
call npm install
echo 启动开发服务器...
npm run dev
pause
