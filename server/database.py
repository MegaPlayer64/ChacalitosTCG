"""
Módulo compartido de base de datos SQLite y helpers de autenticación/temporadas
para el servidor FastAPI + WebSocket de Chacalitos TCG.
"""

import os
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Callable, Optional

# pyrefly: ignore[missing-import]
try:
    import jwt
except ImportError:  # Permite importar utilidades DB/test sin PyJWT instalado
    jwt = None

# --- CONFIGURACIÓN Y CONSTANTES ---
DB_PATH = os.getenv("DB_PATH", "lbsb_server.db")
SECRET_KEY = os.getenv("SECRET_KEY", "CAMBIA_ESTO_POR_UNA_CLAVE_SECRETA_LARGA_Y_ALEATORIA")
if SECRET_KEY == "CAMBIA_ESTO_POR_UNA_CLAVE_SECRETA_LARGA_Y_ALEATORIA":
    print(">> [ADVERTENCIA SEGURIDAD] SECRET_KEY JWT usando valor por defecto. Define la variable de entorno SECRET_KEY en producción.")
ALGORITHM = "HS256"
TOKEN_EXPIRE_DAYS = 30
INITIAL_ELO = 1000
ELO_K_FACTOR = 32


def get_connection() -> sqlite3.Connection:
    """Abre una conexión SQLite configurada con Row factory, Foreign Keys y WAL."""
    conn = sqlite3.connect(DB_PATH, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 15000")
    return conn


def compute_rank(elo: int) -> str:
    """Calcula el nombre del rango competitivo según el ELO actual."""
    if elo < 950:
        return "Hierro"
    if elo < 1100:
        return "Bronce"
    if elo < 1250:
        return "Plata"
    if elo < 1450:
        return "Oro"
    if elo < 1700:
        return "Platino"
    if elo < 1950:
        return "Diamante"
    return "Maestro Chacal"


def calculate_elo_delta(winner_elo: int, loser_elo: int, k: int = ELO_K_FACTOR) -> tuple[int, int]:
    """Calcula la variación de ELO (K=32 por defecto) entre ganador y perdedor."""
    expected_winner = 1.0 / (1.0 + 10.0 ** ((loser_elo - winner_elo) / 400.0))
    delta_w = max(1, round(k * (1.0 - expected_winner)))
    delta_l = -delta_w
    return delta_w, delta_l


# Recompensas al cierre de temporada PvP (por mayor rango alcanzado + bono Top Mundial)
RANK_REWARDS = {
    "Hierro": {"coins": 50, "tickets": 0},
    "Bronce": {"coins": 100, "tickets": 0},
    "Plata": {"coins": 180, "tickets": 1},
    "Oro": {"coins": 300, "tickets": 1},
    "Platino": {"coins": 450, "tickets": 2},
    "Diamante": {"coins": 650, "tickets": 3},
    "Maestro Chacal": {"coins": 900, "tickets": 4},
}


def compute_season_reward(highest_rango: str, rank_pos: Optional[int]) -> dict:
    """Calcula monedas y tickets por mayor rango alcanzado más bono de Top Mundial."""
    base = RANK_REWARDS.get(highest_rango, RANK_REWARDS["Bronce"])
    coins = int(base["coins"])
    tickets = int(base["tickets"])
    top_tier = None

    if rank_pos is not None:
        if rank_pos == 1:
            coins += 600
            tickets += 3
            top_tier = "Top 1 Mundial"
        elif rank_pos <= 3:
            coins += 400
            tickets += 2
            top_tier = "Top 3 Mundial"
        elif rank_pos <= 10:
            coins += 250
            tickets += 1
            top_tier = "Top 10 Mundial"
        elif rank_pos <= 50:
            coins += 120
            tickets += 1
            top_tier = "Top 50 Mundial"

    return {
        "coins": coins,
        "tickets": tickets,
        "rango_alcanzado": highest_rango,
        "rank_pos": rank_pos,
        "top_tier": top_tier,
    }


def get_current_bp_season_info() -> tuple[str, str]:
    """Lee la temporada activa del Pase de Batalla para sincronizar reinicios de PvP."""
    import json
    now = datetime.now()
    year_str = now.strftime("%Y")
    month_str = now.strftime("%m")
    bp_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "src", "data", "battle_pass_season.json",
    )
    season_id = month_str
    season_name = f"Temporada {year_str}-{month_str}"
    try:
        with open(bp_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if isinstance(cfg, dict):
            entry = cfg.get(month_str) or (cfg if "season_name" in cfg else None)
            if isinstance(entry, dict):
                season_id = str(entry.get("season_id", month_str))
                season_name = str(entry.get("season_name", season_name))
    except Exception:
        pass
    return f"{year_str}-{season_id}", season_name


def init_db():
    """Inicializa todas las tablas de SQLite y crea una temporada activa por defecto si falta."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            profile_data TEXT DEFAULT '{}',
            last_synced REAL DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS friendships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            friend_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at REAL NOT NULL,
            UNIQUE(user_id, friend_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(friend_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS seasons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            fecha_inicio REAL NOT NULL,
            fecha_fin REAL NOT NULL,
            activa INTEGER NOT NULL DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS season_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            season_id INTEGER NOT NULL,
            elo INTEGER NOT NULL DEFAULT 1000,
            rango TEXT NOT NULL DEFAULT 'Bronce',
            wins INTEGER NOT NULL DEFAULT 0,
            losses INTEGER NOT NULL DEFAULT 0,
            highest_elo INTEGER NOT NULL DEFAULT 1000,
            highest_rango TEXT NOT NULL DEFAULT 'Bronce',
            UNIQUE(user_id, season_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(season_id) REFERENCES seasons(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS season_rewards_claimed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            season_id INTEGER NOT NULL,
            rango_alcanzado TEXT NOT NULL,
            rank_pos INTEGER,
            coins INTEGER NOT NULL DEFAULT 0,
            tickets INTEGER NOT NULL DEFAULT 0,
            claimed_at REAL NOT NULL,
            UNIQUE(user_id, season_id),
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY(season_id) REFERENCES seasons(id) ON DELETE CASCADE
        )
    """)

    # Migraciones seguras para bases de datos existentes
    for alter_sql in (
        "ALTER TABLE seasons ADD COLUMN bp_season_key TEXT",
        "ALTER TABLE season_stats ADD COLUMN highest_elo INTEGER NOT NULL DEFAULT 1000",
        "ALTER TABLE season_stats ADD COLUMN highest_rango TEXT NOT NULL DEFAULT 'Bronce'",
    ):
        try:
            cursor.execute(alter_sql)
        except sqlite3.OperationalError:
            pass

    # Garantizar al menos 1 temporada activa inicial sincronizada con el Pase de Batalla
    bp_key, bp_name = get_current_bp_season_info()
    cursor.execute("SELECT id FROM seasons WHERE activa = 1 LIMIT 1")
    if cursor.fetchone() is None:
        now = time.time()
        fin = now + 60 * 24 * 3600
        cursor.execute(
            "INSERT INTO seasons (nombre, fecha_inicio, fecha_fin, activa, bp_season_key) VALUES (?, ?, ?, 1, ?)",
            (f"PvP {bp_name}", now, fin, bp_key),
        )

    conn.commit()
    conn.close()


# --- AUTENTICACIÓN JWT ---

def create_access_token(user_id: int, username: str) -> str:
    if jwt is None:
        raise RuntimeError("PyJWT no está instalado en este entorno.")
    expires = datetime.utcnow() + timedelta(days=TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "username": username, "exp": expires}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """Decodifica y valida un token JWT. Retorna {'user_id': int, 'username': str} o None."""
    if not token or jwt is None:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            return None
        return {
            "user_id": int(sub),
            "username": str(payload.get("username", "")),
        }
    except Exception:
        return None


def get_username_by_id(user_id: int) -> Optional[str]:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT username FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row["username"] if row else None


# --- TEMPORADAS Y COMPETITIVO ---

def get_active_season(conn: Optional[sqlite3.Connection] = None) -> dict:
    """Obtiene la temporada activa sincronizada con el Pase de Batalla (rotándola si cambió)."""
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    cursor = conn.cursor()

    bp_key, bp_name = get_current_bp_season_info()
    cursor.execute(
        "SELECT id, nombre, fecha_inicio, fecha_fin, activa, bp_season_key FROM seasons WHERE activa = 1 ORDER BY id DESC LIMIT 1"
    )
    row = cursor.fetchone()

    if row is not None and not row["bp_season_key"]:
        # Migración en caliente de temporada heredada sin clave de Pase de Batalla
        cursor.execute(
            "UPDATE seasons SET bp_season_key = ? WHERE id = ?",
            (bp_key, row["id"]),
        )
        conn.commit()
        cursor.execute(
            "SELECT id, nombre, fecha_inicio, fecha_fin, activa, bp_season_key FROM seasons WHERE id = ?",
            (row["id"],),
        )
        row = cursor.fetchone()
    elif row is not None and row["bp_season_key"] != bp_key:
        # La temporada del Pase de Batalla cambió: cerrar la anterior y abrir la nueva
        now = time.time()
        cursor.execute(
            "UPDATE seasons SET activa = 0, fecha_fin = ? WHERE activa = 1",
            (now,),
        )
        row = None

    if row is None:
        now = time.time()
        fin = now + 60 * 24 * 3600
        cursor.execute(
            "INSERT INTO seasons (nombre, fecha_inicio, fecha_fin, activa, bp_season_key) VALUES (?, ?, ?, 1, ?)",
            (f"PvP {bp_name}", now, fin, bp_key),
        )
        conn.commit()
        season_id = cursor.lastrowid
        cursor.execute(
            "SELECT id, nombre, fecha_inicio, fecha_fin, activa, bp_season_key FROM seasons WHERE id = ?",
            (season_id,),
        )
        row = cursor.fetchone()

    result = dict(row)
    if own_conn:
        conn.close()
    return result


def get_or_create_season_stats(
    user_id: int,
    season_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> dict:
    """Obtiene o inicializa las estadísticas del usuario en la temporada indicada."""
    own_conn = conn is None
    if own_conn:
        conn = get_connection()
    cursor = conn.cursor()

    if season_id is None:
        season = get_active_season(conn=conn)
        season_id = season["id"]

    cursor.execute(
        """
        SELECT id, user_id, season_id, elo, rango, wins, losses, highest_elo, highest_rango
        FROM season_stats
        WHERE user_id = ? AND season_id = ?
        """,
        (user_id, season_id),
    )
    row = cursor.fetchone()
    if row is None:
        initial_rank = compute_rank(INITIAL_ELO)
        cursor.execute(
            """
            INSERT INTO season_stats (user_id, season_id, elo, rango, wins, losses, highest_elo, highest_rango)
            VALUES (?, ?, ?, ?, 0, 0, ?, ?)
            """,
            (user_id, season_id, INITIAL_ELO, initial_rank, INITIAL_ELO, initial_rank),
        )
        conn.commit()
        cursor.execute(
            """
            SELECT id, user_id, season_id, elo, rango, wins, losses, highest_elo, highest_rango
            FROM season_stats
            WHERE user_id = ? AND season_id = ?
            """,
            (user_id, season_id),
        )
        row = cursor.fetchone()

    stats = dict(row)
    if stats.get("highest_elo") is None:
        stats["highest_elo"] = stats["elo"]
    if not stats.get("highest_rango"):
        stats["highest_rango"] = compute_rank(int(stats["highest_elo"]))

    # Calcular posición actual en el leaderboard de la temporada
    cursor.execute(
        """
        SELECT COUNT(*) + 1 AS pos
        FROM season_stats
        WHERE season_id = ?
          AND (elo > ? OR (elo = ? AND wins > ?))
        """,
        (season_id, stats["elo"], stats["elo"], stats["wins"]),
    )
    pos_row = cursor.fetchone()
    stats["rank_pos"] = int(pos_row["pos"]) if pos_row else 1

    if own_conn:
        conn.close()
    return stats


def record_ranked_match_result(winner_user_id: int, loser_user_id: int) -> dict:
    """
    Actualiza ELO, rango, mayor rango histórico, victorias y derrotas de ambos jugadores
    en la temporada activa. Retorna {'season': dict, 'winner': dict, 'loser': dict}.
    """
    conn = get_connection()
    try:
        season = get_active_season(conn=conn)
        season_id = season["id"]

        w_stats = get_or_create_season_stats(winner_user_id, season_id=season_id, conn=conn)
        l_stats = get_or_create_season_stats(loser_user_id, season_id=season_id, conn=conn)

        old_w_elo = int(w_stats["elo"])
        old_l_elo = int(l_stats["elo"])

        delta_w, delta_l = calculate_elo_delta(old_w_elo, old_l_elo)

        new_w_elo = old_w_elo + delta_w
        new_l_elo = max(0, old_l_elo + delta_l)
        actual_delta_l = new_l_elo - old_l_elo

        new_w_rank = compute_rank(new_w_elo)
        new_l_rank = compute_rank(new_l_elo)

        new_w_highest_elo = max(int(w_stats.get("highest_elo", old_w_elo)), new_w_elo)
        new_w_highest_rank = compute_rank(new_w_highest_elo)
        new_l_highest_elo = max(int(l_stats.get("highest_elo", old_l_elo)), old_l_elo)
        new_l_highest_rank = compute_rank(new_l_highest_elo)

        new_w_wins = int(w_stats["wins"]) + 1
        new_l_losses = int(l_stats["losses"]) + 1

        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE season_stats
            SET elo = ?, rango = ?, wins = ?, highest_elo = ?, highest_rango = ?
            WHERE user_id = ? AND season_id = ?
            """,
            (new_w_elo, new_w_rank, new_w_wins, new_w_highest_elo, new_w_highest_rank, winner_user_id, season_id),
        )
        cursor.execute(
            """
            UPDATE season_stats
            SET elo = ?, rango = ?, losses = ?, highest_elo = ?, highest_rango = ?
            WHERE user_id = ? AND season_id = ?
            """,
            (new_l_elo, new_l_rank, new_l_losses, new_l_highest_elo, new_l_highest_rank, loser_user_id, season_id),
        )
        conn.commit()

        return {
            "season": season,
            "winner": {
                "user_id": winner_user_id,
                "elo": new_w_elo,
                "delta": delta_w,
                "rango": new_w_rank,
                "highest_elo": new_w_highest_elo,
                "highest_rango": new_w_highest_rank,
                "wins": new_w_wins,
                "losses": int(w_stats["losses"]),
            },
            "loser": {
                "user_id": loser_user_id,
                "elo": new_l_elo,
                "delta": actual_delta_l,
                "rango": new_l_rank,
                "highest_elo": new_l_highest_elo,
                "highest_rango": new_l_highest_rank,
                "wins": int(l_stats["wins"]),
                "losses": new_l_losses,
            },
        }
    finally:
        conn.close()


def get_pending_season_rewards(user_id: int) -> list[dict]:
    """Lista las recompensas pendientes de temporadas cerradas en las que participó el usuario."""
    conn = get_connection()
    try:
        # Garantizar rotación si el Pase de Batalla ya cambió
        get_active_season(conn=conn)
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT s.id AS season_id, s.nombre AS season_name, s.bp_season_key,
                   st.elo, st.wins, st.losses, st.highest_elo, st.highest_rango
            FROM season_stats st
            JOIN seasons s ON s.id = st.season_id
            LEFT JOIN season_rewards_claimed c
              ON c.user_id = st.user_id AND c.season_id = st.season_id
            WHERE st.user_id = ?
              AND s.activa = 0
              AND c.id IS NULL
            ORDER BY s.id DESC
            """,
            (user_id,),
        )
        pending = []
        for row in cursor.fetchall():
            season_id = int(row["season_id"])
            elo = int(row["elo"])
            wins = int(row["wins"])
            highest_elo = int(row["highest_elo"]) if row["highest_elo"] is not None else elo
            highest_rango = row["highest_rango"] or compute_rank(highest_elo)

            cursor.execute(
                """
                SELECT COUNT(*) + 1 AS pos
                FROM season_stats
                WHERE season_id = ?
                  AND (elo > ? OR (elo = ? AND wins > ?))
                """,
                (season_id, elo, elo, wins),
            )
            pos_row = cursor.fetchone()
            rank_pos = int(pos_row["pos"]) if pos_row else 1

            reward = compute_season_reward(highest_rango, rank_pos)
            pending.append({
                "season_id": season_id,
                "season_name": row["season_name"],
                "bp_season_key": row["bp_season_key"],
                "highest_elo": highest_elo,
                "highest_rango": highest_rango,
                "rank_pos": rank_pos,
                **reward,
            })
        return pending
    finally:
        conn.close()


def claim_season_reward(user_id: int, season_id: int) -> tuple[bool, str, Optional[dict]]:
    """
    Reclama la recompensa de una temporada cerrada para un usuario.
    Retorna (ok, mensaje, detalle_recompensa_o_None).
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, nombre, activa, bp_season_key FROM seasons WHERE id = ?",
            (season_id,),
        )
        season_row = cursor.fetchone()
        if season_row is None:
            return False, "Temporada no encontrada.", None
        if int(season_row["activa"]) == 1:
            return False, "La temporada aún está activa.", None

        cursor.execute(
            "SELECT id FROM season_rewards_claimed WHERE user_id = ? AND season_id = ?",
            (user_id, season_id),
        )
        if cursor.fetchone() is not None:
            return False, "Ya reclamaste la recompensa de esta temporada.", None

        cursor.execute(
            """
            SELECT elo, wins, highest_elo, highest_rango
            FROM season_stats
            WHERE user_id = ? AND season_id = ?
            """,
            (user_id, season_id),
        )
        st = cursor.fetchone()
        if st is None:
            return False, "No participaste en esta temporada.", None

        elo = int(st["elo"])
        wins = int(st["wins"])
        highest_elo = int(st["highest_elo"]) if st["highest_elo"] is not None else elo
        highest_rango = st["highest_rango"] or compute_rank(highest_elo)

        cursor.execute(
            """
            SELECT COUNT(*) + 1 AS pos
            FROM season_stats
            WHERE season_id = ?
              AND (elo > ? OR (elo = ? AND wins > ?))
            """,
            (season_id, elo, elo, wins),
        )
        pos_row = cursor.fetchone()
        rank_pos = int(pos_row["pos"]) if pos_row else 1

        reward = compute_season_reward(highest_rango, rank_pos)
        now = time.time()
        cursor.execute(
            """
            INSERT INTO season_rewards_claimed
                (user_id, season_id, coins_awarded, tickets_awarded, highest_rango, final_rank_pos, claimed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, season_id, reward["coins"], reward["tickets"], highest_rango, rank_pos, now),
        )
        conn.commit()
        return True, "Recompensa reclamada.", {
            "season_id": season_id,
            "season_name": season_row["nombre"],
            "bp_season_key": season_row["bp_season_key"],
            **reward,
        }
    except sqlite3.IntegrityError:
        return False, "Ya reclamaste la recompensa de esta temporada.", None
    finally:
        conn.close()


def get_leaderboard(limit: int = 50) -> dict:
    """Retorna la temporada activa y el Top N de jugadores ordenados por ELO y victorias."""
    limit_clamped = max(1, min(int(limit), 100))
    conn = get_connection()
    try:
        season = get_active_season(conn=conn)
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id AS user_id, u.username, s.elo, s.rango, s.wins, s.losses
            FROM season_stats s
            JOIN users u ON u.id = s.user_id
            WHERE s.season_id = ?
            ORDER BY s.elo DESC, s.wins DESC, s.losses ASC, u.id ASC
            LIMIT ?
            """,
            (season["id"], limit_clamped),
        )
        entries = []
        for idx, row in enumerate(cursor.fetchall(), start=1):
            entry = dict(row)
            entry["rank_pos"] = idx
            entries.append(entry)
        return {"season": season, "leaderboard": entries}
    finally:
        conn.close()


# --- SISTEMA DE AMIGOS ---

def are_friends(user_a: int, user_b: int) -> bool:
    """Verifica si dos usuarios tienen una amistad aceptada."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id FROM friendships
            WHERE status = 'accepted'
              AND ((user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?))
            LIMIT 1
            """,
            (user_a, user_b, user_b, user_a),
        )
        return cursor.fetchone() is not None
    finally:
        conn.close()


def search_users(current_user_id: int, query: str, limit: int = 15) -> list[dict]:
    """Busca usuarios por nombre (case-insensitive) e indica estado de amistad con el solicitante."""
    q = (query or "").strip().lower()
    if len(q) < 1:
        return []

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, username
            FROM users
            WHERE id != ? AND LOWER(username) LIKE ?
            ORDER BY username ASC
            LIMIT ?
            """,
            (current_user_id, f"%{q}%", limit),
        )
        users_found = [dict(r) for r in cursor.fetchall()]

        for u in users_found:
            uid = u["id"]
            cursor.execute(
                """
                SELECT id, user_id, friend_id, status
                FROM friendships
                WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)
                LIMIT 1
                """,
                (current_user_id, uid, uid, current_user_id),
            )
            rel = cursor.fetchone()
            if rel is None:
                u["friendship_status"] = None
            elif rel["status"] == "accepted":
                u["friendship_status"] = "accepted"
            elif rel["user_id"] == current_user_id:
                u["friendship_status"] = "pending_sent"
            else:
                u["friendship_status"] = "pending_received"
                u["friendship_id"] = rel["id"]

        return users_found
    finally:
        conn.close()


def create_friend_request(
    from_user_id: int,
    friend_id: Optional[int] = None,
    username: Optional[str] = None,
) -> tuple[bool, str, Optional[dict]]:
    """
    Crea una solicitud de amistad. Si el destinatario ya envió una solicitud previa,
    la acepta automáticamente.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        target_row = None

        if friend_id is not None:
            cursor.execute("SELECT id, username FROM users WHERE id = ?", (int(friend_id),))
            target_row = cursor.fetchone()
        elif username:
            clean_name = username.strip().lower()
            cursor.execute("SELECT id, username FROM users WHERE LOWER(username) = ?", (clean_name,))
            target_row = cursor.fetchone()

        if target_row is None:
            return False, "Usuario no encontrado.", None

        target_id = int(target_row["id"])
        target_name = target_row["username"]

        if target_id == from_user_id:
            return False, "No puedes agregarte a ti mismo como amigo.", None

        cursor.execute(
            """
            SELECT id, user_id, friend_id, status
            FROM friendships
            WHERE (user_id = ? AND friend_id = ?) OR (user_id = ? AND friend_id = ?)
            LIMIT 1
            """,
            (from_user_id, target_id, target_id, from_user_id),
        )
        existing = cursor.fetchone()

        if existing is not None:
            if existing["status"] == "accepted":
                return False, f"Ya eres amigo de {target_name}.", None
            if existing["user_id"] == from_user_id:
                return False, f"Ya enviaste una solicitud pendiente a {target_name}.", None
            # El otro usuario ya nos había enviado solicitud: aceptar automáticamente
            cursor.execute(
                "UPDATE friendships SET status = 'accepted' WHERE id = ?",
                (existing["id"],),
            )
            conn.commit()
            return True, f"Solicitud mutua aceptada: ahora eres amigo de {target_name}.", {
                "friendship_id": existing["id"],
                "status": "accepted",
                "friend_id": target_id,
                "friend_username": target_name,
            }

        now = time.time()
        cursor.execute(
            "INSERT INTO friendships (user_id, friend_id, status, created_at) VALUES (?, ?, 'pending', ?)",
            (from_user_id, target_id, now),
        )
        conn.commit()
        fid = cursor.lastrowid
        return True, f"Solicitud de amistad enviada a {target_name}.", {
            "friendship_id": fid,
            "status": "pending",
            "friend_id": target_id,
            "friend_username": target_name,
        }
    finally:
        conn.close()


def respond_friend_request(current_user_id: int, friendship_id: int, action: str) -> tuple[bool, str]:
    """Acepta o rechaza una solicitud de amistad pendiente dirigida a current_user_id."""
    action_clean = (action or "").strip().lower()
    if action_clean not in ("accept", "reject"):
        return False, "Acción inválida. Usa 'accept' o 'reject'."

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, user_id, friend_id, status FROM friendships WHERE id = ?",
            (int(friendship_id),),
        )
        row = cursor.fetchone()
        if row is None:
            return False, "Solicitud de amistad no encontrada."
        if int(row["friend_id"]) != int(current_user_id):
            return False, "No tienes permiso para responder esta solicitud."
        if row["status"] != "pending":
            return False, "Esta solicitud ya fue procesada."

        if action_clean == "accept":
            cursor.execute("UPDATE friendships SET status = 'accepted' WHERE id = ?", (friendship_id,))
            conn.commit()
            return True, "Solicitud de amistad aceptada."
        else:
            cursor.execute("DELETE FROM friendships WHERE id = ?", (friendship_id,))
            conn.commit()
            return True, "Solicitud de amistad rechazada."
    finally:
        conn.close()


def list_friendships_data(
    current_user_id: int,
    online_lookup_fn: Optional[Callable[[int], dict]] = None,
) -> dict:
    """
    Retorna:
    - friends: lista de amigos aceptados con estado en tiempo real y rango de temporada activa
    - incoming_requests: solicitudes pendientes recibidas
    - outgoing_requests: solicitudes pendientes enviadas
    """
    conn = get_connection()
    try:
        season = get_active_season(conn=conn)
        season_id = season["id"]
        cursor = conn.cursor()

        # Amigos aceptados
        cursor.execute(
            """
            SELECT
                f.id AS friendship_id,
                u.id AS user_id,
                u.username AS username,
                f.created_at AS created_at,
                COALESCE(s.elo, 1000) AS elo,
                COALESCE(s.rango, 'Bronce') AS rango
            FROM friendships f
            JOIN users u ON u.id = CASE WHEN f.user_id = ? THEN f.friend_id ELSE f.user_id END
            LEFT JOIN season_stats s ON s.user_id = u.id AND s.season_id = ?
            WHERE f.status = 'accepted'
              AND (f.user_id = ? OR f.friend_id = ?)
            ORDER BY u.username ASC
            """,
            (current_user_id, season_id, current_user_id, current_user_id),
        )
        friends = []
        for row in cursor.fetchall():
            item = dict(row)
            if online_lookup_fn:
                rt = online_lookup_fn(int(item["user_id"])) or {}
                item["online"] = bool(rt.get("online", False))
                item["in_game"] = bool(rt.get("in_game", False))
            else:
                item["online"] = False
                item["in_game"] = False
            friends.append(item)

        # Ordenar amigos: conectados primero, luego alfabético
        friends.sort(key=lambda x: (not x["online"], x["username"].lower()))

        # Solicitudes recibidas pendientes
        cursor.execute(
            """
            SELECT f.id AS friendship_id, u.id AS user_id, u.username, f.created_at
            FROM friendships f
            JOIN users u ON u.id = f.user_id
            WHERE f.friend_id = ? AND f.status = 'pending'
            ORDER BY f.created_at DESC
            """,
            (current_user_id,),
        )
        incoming = [dict(r) for r in cursor.fetchall()]

        # Solicitudes enviadas pendientes
        cursor.execute(
            """
            SELECT f.id AS friendship_id, u.id AS user_id, u.username, f.created_at
            FROM friendships f
            JOIN users u ON u.id = f.friend_id
            WHERE f.user_id = ? AND f.status = 'pending'
            ORDER BY f.created_at DESC
            """,
            (current_user_id,),
        )
        outgoing = [dict(r) for r in cursor.fetchall()]

        return {
            "friends": friends,
            "incoming_requests": incoming,
            "outgoing_requests": outgoing,
        }
    finally:
        conn.close()
