from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
import json
import logging
import io
import csv

from .database import engine, get_db, Base
from .models import SensorData
from .schemas import SensorDataCreate, SensorDataResponse, HistoryResponse
from .auth import authenticate_websocket, get_token_from_header

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="工业数据采集系统 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "工业数据采集系统 API 服务", "status": "running"}


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.websocket("/ws/data")
async def websocket_endpoint(websocket: WebSocket, db: Session = Depends(get_db)):
    is_authenticated = await authenticate_websocket(websocket)

    if not is_authenticated:
        await websocket.accept()
        await websocket.send_json({
            "status": "error",
            "message": "鉴权失败：缺少或无效的 Token"
        })
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        logger.warning("WebSocket 连接被拒绝：鉴权失败")
        return

    await websocket.accept()
    logger.info("WebSocket 连接已建立（已鉴权）")

    try:
        while True:
            data = await websocket.receive_text()
            try:
                sensor_data = json.loads(data)

                if "temp" in sensor_data and "hum" in sensor_data:
                    timestamp_str = sensor_data.get("timestamp")
                    if timestamp_str:
                        try:
                            timestamp = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
                        except ValueError:
                            timestamp = datetime.utcnow()
                    else:
                        timestamp = datetime.utcnow()

                    db_data = SensorData(
                        temp=float(sensor_data["temp"]),
                        hum=float(sensor_data["hum"]),
                        timestamp=timestamp,
                        received_at=datetime.utcnow()
                    )
                    db.add(db_data)
                    db.commit()
                    db.refresh(db_data)

                    logger.info(f"已保存数据 - 温度: {db_data.temp}°C, 湿度: {db_data.hum}%")

                    await websocket.send_json({
                        "status": "success",
                        "message": "数据已保存",
                        "id": db_data.id
                    })
                else:
                    await websocket.send_json({
                        "status": "error",
                        "message": "数据格式错误，缺少 temp 或 hum 字段"
                    })

            except json.JSONDecodeError:
                logger.warning(f"无法解析 JSON 数据: {data}")
                await websocket.send_json({
                    "status": "error",
                    "message": "无效的 JSON 格式"
                })
            except Exception as e:
                logger.error(f"处理数据时出错: {e}")
                db.rollback()
                await websocket.send_json({
                    "status": "error",
                    "message": f"处理数据失败: {str(e)}"
                })

    except WebSocketDisconnect:
        logger.info("WebSocket 连接已断开")
    except Exception as e:
        logger.error(f"WebSocket 错误: {e}")
    finally:
        try:
            await websocket.close()
        except:
            pass


@app.get("/api/history", response_model=HistoryResponse)
async def get_history(
    hours: int = 1,
    db: Session = Depends(get_db),
    _token: str = Depends(get_token_from_header)
):
    if hours <= 0 or hours > 24:
        raise HTTPException(status_code=400, detail="hours 参数必须在 1-24 之间")

    time_threshold = datetime.utcnow() - timedelta(hours=hours)

    records = db.query(SensorData)\
        .filter(SensorData.timestamp >= time_threshold)\
        .order_by(SensorData.timestamp.asc())\
        .all()

    response_data = [
        SensorDataResponse(
            temp=r.temp,
            hum=r.hum,
            timestamp=r.timestamp
        )
        for r in records
    ]

    return HistoryResponse(
        data=response_data,
        count=len(response_data)
    )


@app.post("/api/data", status_code=201)
async def create_data(
    data: SensorDataCreate,
    db: Session = Depends(get_db),
    _token: str = Depends(get_token_from_header)
):
    try:
        try:
            timestamp = datetime.fromisoformat(data.timestamp.replace("Z", "+00:00"))
        except ValueError:
            timestamp = datetime.utcnow()

        db_data = SensorData(
            temp=data.temp,
            hum=data.hum,
            timestamp=timestamp,
            received_at=datetime.utcnow()
        )
        db.add(db_data)
        db.commit()
        db.refresh(db_data)

        return {"status": "success", "id": db_data.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/data/latest")
async def get_latest_data(
    db: Session = Depends(get_db),
    _token: str = Depends(get_token_from_header)
):
    latest = db.query(SensorData)\
        .order_by(SensorData.timestamp.desc())\
        .first()

    if not latest:
        raise HTTPException(status_code=404, detail="暂无数据")

    return SensorDataResponse(
        temp=latest.temp,
        hum=latest.hum,
        timestamp=latest.timestamp
    )


@app.get("/api/export/csv")
async def export_csv(
    hours: int = 1,
    db: Session = Depends(get_db),
    _token: str = Depends(get_token_from_header)
):
    if hours <= 0 or hours > 24:
        raise HTTPException(status_code=400, detail="hours 参数必须在 1-24 之间")

    time_threshold = datetime.utcnow() - timedelta(hours=hours)

    records = db.query(SensorData)\
        .filter(SensorData.timestamp >= time_threshold)\
        .order_by(SensorData.timestamp.asc())\
        .all()

    if not records:
        raise HTTPException(status_code=404, detail="暂无数据可导出")

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["ID", "温度(°C)", "湿度(%)", "时间戳", "接收时间"])

    for record in records:
        writer.writerow([
            record.id,
            f"{record.temp:.2f}",
            f"{record.hum:.2f}",
            record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            record.received_at.strftime("%Y-%m-%d %H:%M:%S") if record.received_at else ""
        ])

    buffer.seek(0)
    filename = f"sensor_data_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Cache-Control": "no-cache"
        }
    )
