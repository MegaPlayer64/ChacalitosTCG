import sqlite3
import json
import re
import time
from collections import defaultdict, deque
from typing import Optional
# pyrefly: ignore[missing-import]
import jwt
# pyrefly: ignore[missing-import]
from fastapi import FastAPI, HTTPException, Depends, Header, Query, Request, status
# pyrefly: ignore[missing-import]
from pydantic import BaseModel
# pyrefly: ignore[missing-import]
import passlib.hash as _hash

from server.database import (
    DB_PATH,
    SECRET_KEY,
    ALGORITHM,
    init_db,
    get_connection,
    create_access_token,
    get_active_season,
    get_or_create_season_stats,
    get_leaderboard,
    search_users,
    create_friend_request,
    respond_friend_request,
    list_friendships_data,
)
# Importar el router de matchmaking WebSocket y room_manager
from server.online_server import router as online_router, room_manager

app = FastAPI(title="ChacalitosTCG - Auth, Sync & Matchmaking API")

# Registrar rutas de WebSockets (/ws)
app.include_router(online_router)

# Inicializar tablas SQLite (users, friendships, seasons, season_stats)
init_db()

# --- CONSTANTES Y RATE LIMITING DE SEGURIDAD ---
USERNAME_RE = re.compile(r"^[a-z0-9_.-]{3,24}$")
MAX_PROFILE_BYTES = 512_000  # 500 KB
_SENSITIVE_PROFILE_KEYS = frozenset({"auth_token", "user_id"})


class _RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: float) -> bool:
        now = time.monotonic()
        bucket = self._hits[key]
        cutoff = now - window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            return False
        bucket.append(now)
        return True


_rate_limiter = _RateLimiter()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _enforce_rate_limit(key: str, max_requests: int, window_seconds: float):
    if not _rate_limiter.check(key, max_requests, window_seconds):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demasiadas solicitudes. Intenta nuevamente en unos segundos.",
        )


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.get("/health")
def health_check():
    import os
    return {"status": "ok", "version": os.getenv("APP_VERSION", "0.2.0-beta")}


# --- MODELOS DE DATOS ---
class UserAuth(BaseModel):
    username: str
    password: str


class ProfileSyncPayload(BaseModel):
    profile_data: dict


class FriendRequestPayload(BaseModel):
    friend_id: Optional[int] = None
    username: Optional[str] = None


class FriendRespondPayload(BaseModel):
    friendship_id: int
    action: str  # "accept" o "reject"


# --- HELPER DE AUTENTICACIÓN ---
def get_current_user_id(authorization: Optional[str] = Header(None)) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token no proporcionado")

    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            raise ValueError("missing sub")
        return int(sub)
    except (jwt.PyJWTError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido o expirado")


# --- ENDPOINTS DE AUTENTICACIÓN Y SINCRONIZACIÓN ---
@app.post("/api/register")
def register(user: UserAuth, request: Request):
    _enforce_rate_limit(f"reg:{_client_ip(request)}", max_requests=5, window_seconds=60.0)
    username_clean = user.username.strip().lower()
    if not USERNAME_RE.match(username_clean):
        raise HTTPException(
            status_code=400,
            detail="Usuario inválido (3 a 24 caracteres: letras, números, punto, guion o guion bajo).",
        )
    if len(user.password) < 6 or len(user.password) > 128:
        raise HTTPException(
            status_code=400,
            detail="La contraseña debe tener entre 6 y 128 caracteres.",
        )

    hashed_pw = _hash.bcrypt.hash(user.password)

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, last_synced) VALUES (?, ?, ?)",
            (username_clean, hashed_pw, time.time())
        )
        conn.commit()
        user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")

    conn.close()
    # Inicializar stats de la temporada activa para el nuevo jugador
    get_or_create_season_stats(user_id)
    token = create_access_token(user_id, username_clean)
    return {"status": "success", "token": token, "user_id": user_id, "username": username_clean}


@app.post("/api/login")
def login(user: UserAuth, request: Request):
    _enforce_rate_limit(f"login:{_client_ip(request)}", max_requests=10, window_seconds=60.0)
    username_clean = user.username.strip().lower()
    if not username_clean or len(user.password) > 128:
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, password_hash FROM users WHERE username = ?", (username_clean,))
    row = cursor.fetchone()
    conn.close()

    if not row or not _hash.bcrypt.verify(user.password, row[1]):
        raise HTTPException(status_code=401, detail="Credenciales incorrectas")

    user_id = row[0]
    get_or_create_season_stats(user_id)
    token = create_access_token(user_id, username_clean)
    return {"status": "success", "token": token, "user_id": user_id, "username": username_clean}


@app.get("/api/sync")
def pull_profile(user_id: int = Depends(get_current_user_id)):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT profile_data, last_synced FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    raw_json, last_synced = row[0], row[1]
    profile_dict = json.loads(raw_json) if raw_json else {}
    return {"profile_data": profile_dict, "last_synced": last_synced}


@app.post("/api/sync")
def push_profile(payload: ProfileSyncPayload, user_id: int = Depends(get_current_user_id)):
    _enforce_rate_limit(f"sync:{user_id}", max_requests=15, window_seconds=60.0)
    sanitized = {
        k: v for k, v in (payload.profile_data or {}).items()
        if k not in _SENSITIVE_PROFILE_KEYS
    }
    json_str = json.dumps(sanitized, ensure_ascii=False)
    if len(json_str.encode("utf-8")) > MAX_PROFILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="El perfil excede el tamaño máximo permitido (500 KB).",
        )

    now = time.time()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET profile_data = ?, last_synced = ? WHERE id = ?",
        (json_str, now, user_id)
    )
    conn.commit()
    conn.close()

    return {"status": "synced", "last_synced": now}


# --- ENDPOINTS DE AMIGOS ---
@app.get("/api/users/search")
def api_search_users(
    q: str = Query("", min_length=1),
    user_id: int = Depends(get_current_user_id),
):
    results = search_users(user_id, q)
    return {"users": results}


@app.post("/api/friends/request")
def api_send_friend_request(
    payload: FriendRequestPayload,
    user_id: int = Depends(get_current_user_id),
):
    _enforce_rate_limit(f"friend_req:{user_id}", max_requests=10, window_seconds=60.0)
    if payload.friend_id is None and not payload.username:
        raise HTTPException(status_code=400, detail="Debes indicar friend_id o username")

    ok, msg, data = create_friend_request(
        from_user_id=user_id,
        friend_id=payload.friend_id,
        username=payload.username,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "success", "message": msg, "friendship": data}


@app.post("/api/friends/respond")
def api_respond_friend_request(
    payload: FriendRespondPayload,
    user_id: int = Depends(get_current_user_id),
):
    ok, msg = respond_friend_request(user_id, payload.friendship_id, payload.action)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "success", "message": msg}


@app.get("/api/friends")
def api_list_friends(user_id: int = Depends(get_current_user_id)):
    data = list_friendships_data(
        current_user_id=user_id,
        online_lookup_fn=room_manager.get_user_realtime_status,
    )
    return data


# --- ENDPOINTS DE TEMPORADAS Y COMPETITIVO ---
@app.get("/api/season/current")
def api_current_season(user_id: int = Depends(get_current_user_id)):
    season = get_active_season()
    stats = get_or_create_season_stats(user_id, season_id=season["id"])
    return {"season": season, "stats": stats}


class SeasonClaimPayload(BaseModel):
    season_id: int


@app.get("/api/season/rewards/pending")
def api_pending_season_rewards(user_id: int = Depends(get_current_user_id)):
    from server.database import get_pending_season_rewards
    return {"pending_rewards": get_pending_season_rewards(user_id)}


@app.post("/api/season/rewards/claim")
def api_claim_season_reward(
    payload: SeasonClaimPayload,
    user_id: int = Depends(get_current_user_id),
):
    from server.database import claim_season_reward
    ok, msg, data = claim_season_reward(user_id, payload.season_id)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    return {"status": "success", "message": msg, "reward": data}


@app.get("/api/leaderboard")
def api_leaderboard(limit: int = Query(50, ge=1, le=100)):
    return get_leaderboard(limit=limit)
