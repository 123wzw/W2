from pydantic import BaseModel
from datetime import datetime
from typing import List


class SensorDataCreate(BaseModel):
    temp: float
    hum: float
    timestamp: str


class SensorDataResponse(BaseModel):
    temp: float
    hum: float
    timestamp: datetime

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    data: List[SensorDataResponse]
    count: int
