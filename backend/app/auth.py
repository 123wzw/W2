import os
from fastapi import WebSocket, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_TOKEN = os.getenv("WS_TOKEN", "your-secret-token-here")

security = HTTPBearer(auto_error=False)


def verify_token(token: str) -> bool:
    return token == SECRET_TOKEN


async def get_token_from_header(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少 Authorization Header"
        )
    token = credentials.credentials
    if not verify_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的 Token"
        )
    return token


async def authenticate_websocket(websocket: WebSocket) -> bool:
    query_params = websocket.query_params
    token = query_params.get("token")

    if not token:
        auth_header = websocket.headers.get("authorization") or websocket.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]

    if not token:
        return False

    return verify_token(token)
