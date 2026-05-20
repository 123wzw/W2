# 工业数据采集系统

一个基于 Web Serial API 的工业温湿度数据采集系统，支持实时数据展示和历史数据查询。

## 功能特性

- **串口连接**: 使用 Web Serial API 连接本地串口设备，波特率 9600
- **实时数据展示**: ECharts 实时折线图展示温湿度数据
- **数据模拟**: 内置模拟数据功能，方便开发测试
- **WebSocket 通信**: 前端通过 WebSocket 将数据发送到后端
- **Token 鉴权**: WebSocket 和 REST API 均支持 Token 鉴权
- **数据持久化**: SQLite 数据库存储历史数据
- **历史查询**: RESTful API 查询最近 1 小时的历史数据

## 技术栈

### 前端
- Vue 3 + TypeScript
- Vite
- ECharts
- Web Serial API
- Composable 架构

### 后端
- FastAPI
- SQLAlchemy
- SQLite
- Uvicorn
- Bearer Token 鉴权

## 快速开始

### 方式一：使用 Docker 启动后端

```bash
docker-compose up -d
```

后端服务将在 `http://localhost:8000` 启动。

### 方式二：本地启动

#### 启动后端服务

**Windows:**
```bash
start-backend.bat
```

**手动启动:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
set WS_TOKEN=your-secret-token-here
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 启动前端服务

**Windows:**
```bash
start-frontend.bat
```

**手动启动:**
```bash
cd frontend
npm install
npm run dev
```

前端服务将在 `http://localhost:5173` 启动。

## 鉴权说明

系统使用简单的 Token 鉴权机制：

### WebSocket 鉴权
- Token 通过 URL Query 参数传递：`ws://localhost:8000/ws/data?token=your-secret-token-here`
- 或通过 Header 传递：`Authorization: Bearer your-secret-token-here`

### REST API 鉴权
- 在请求 Header 中携带：`Authorization: Bearer your-secret-token-here`

### 配置 Token
- **后端**: 设置环境变量 `WS_TOKEN`，默认为 `your-secret-token-here`
- **前端**: 修改 `frontend/src/services/wsService.ts` 中的 `WS_TOKEN` 常量

## 使用说明

### 1. 连接串口设备

1. 确保串口设备已连接到电脑
2. 打开浏览器访问 `http://localhost:5173`
3. 点击「连接串口」按钮，选择对应的串口设备
4. 系统将自动开始读取并显示数据

### 2. 使用模拟数据

如果没有实际的串口设备，可以使用模拟数据功能：

1. 点击「模拟数据」按钮
2. 系统将生成模拟的温湿度数据并实时展示

### 3. 查看历史数据

1. 确保后端服务已启动
2. 点击「刷新历史数据」按钮
3. 查看最近 1 小时的数据统计

## API 接口

| 接口 | 方法 | 鉴权 | 说明 |
|------|------|------|------|
| `/ws/data` | WebSocket | 是 | 接收传感器数据 (token 通过 query 传递) |
| `/api/history` | GET | 是 | 查询历史数据 (参数: hours=1) |
| `/api/export/csv` | GET | 是 | 导出历史数据为 CSV (参数: hours=1) |
| `/api/data` | POST | 是 | 手动提交数据 |
| `/api/data/latest` | GET | 是 | 获取最新数据 |
| `/api/health` | GET | 否 | 健康检查 |

### WebSocket 示例

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/data?token=your-secret-token-here');
ws.onopen = () => {
  ws.send(JSON.stringify({
    temp: 25.5,
    hum: 60.0,
    timestamp: new Date().toISOString()
  }));
};
```

### REST API 示例

```bash
curl -H "Authorization: Bearer your-secret-token-here" \
  http://localhost:8000/api/history?hours=1
```

## 数据格式

串口设备发送的数据格式应为 JSON：

```json
{"temp": 25.5, "hum": 60.0, "timestamp": "2024-01-01T12:00:00Z"}
```

## 注意事项

1. Web Serial API 仅支持 Chrome 和 Edge 浏览器
2. 访问串口需要 HTTPS 或 localhost 环境
3. 确保串口设备的波特率设置为 9600
4. 生产环境请修改默认的 Token 配置

## 项目结构

```
W2/
├── frontend/              # 前端项目
│   ├── src/
│   │   ├── components/    # Vue 组件
│   │   ├── composables/   # Vue Composable 函数
│   │   │   └── useSerial.ts  # 串口操作 Composable
│   │   ├── services/      # 服务层 (WebSocket)
│   │   ├── types/         # TypeScript 类型定义
│   │   ├── App.vue
│   │   └── main.ts
│   ├── package.json
│   └── vite.config.ts
├── backend/               # 后端项目
│   ├── app/
│   │   ├── main.py        # FastAPI 主应用
│   │   ├── auth.py        # Token 鉴权逻辑
│   │   ├── models.py      # 数据模型
│   │   ├── schemas.py     # Pydantic 模型
│   │   └── database.py    # 数据库配置
│   ├── requirements.txt
│   └── Dockerfile
├── docker-compose.yml
├── start-backend.bat
├── start-frontend.bat
└── README.md
```
