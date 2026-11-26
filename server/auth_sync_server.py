import sqlite3
import json
import time
from typing import Optional
# pyrefly: ignore[missing-import]
import jwt
# pyrefly: ignore[missing-import]
from fastapi import FastAPI, HTTPException, Depends, Header, Query, status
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

    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return int(payload.get("sub"))
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido o expirado")


# --- ENDPOINTS DE AUTENTICACIÓN Y SINCRONIZACIÓN ---
@app.post("/api/register")
def register(user: UserAuth):
    username_clean = user.username.strip().lower()
    if len(username_clean) < 3 or len(user.password) < 4:
        raise HTTPException(status_code=400, detail="Usuario o contraseña demasiado cortos")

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
def login(user: UserAuth):
    username_clean = user.username.strip().lower()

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
    now = time.time()
    json_str = json.dumps(payload.profile_data, ensure_ascii=False)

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


@app.get("/api/leaderboard")
def api_leaderboard(limit: int = Query(50, ge=1, le=100)):
    return get_leaderboard(limit=limit)
