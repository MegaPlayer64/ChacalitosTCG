import asyncio
import json
import uuid
import random
import string
import time
import logging
from typing import Optional
# pyrefly: ignore[missing-import]
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from server.database import (
    decode_access_token,
    get_username_by_id,
    get_or_create_season_stats,
    record_ranked_match_result,
    are_friends,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

router = APIRouter()

CONSENSUS_TIMEOUT_SECONDS = 5.0
RANKED_BASE_RANGE = 100
RANKED_STEP_SECONDS = 5.0
RANKED_STEP_ELO = 100
RANKED_OPEN_AFTER_SECONDS = 30.0


class Room:
    def __init__(
        self,
        room_id: str,
        p1_ws: WebSocket,
        p2_ws: WebSocket,
        p1_role: int,
        p2_role: int,
        match_mode: str = "casual",
        p1_uid: Optional[int] = None,
        p2_uid: Optional[int] = None,
    ):
        self.room_id = room_id
        self.p1_ws = p1_ws
        self.p2_ws = p2_ws
        self.p1_role = p1_role
        self.p2_role = p2_role
        self.match_mode = match_mode  # "casual" | "friendly" | "ranked"
        self.p1_uid = p1_uid
        self.p2_uid = p2_uid

        self.finished = False
        self.reports: dict[WebSocket, int] = {}
        self.consensus_task: Optional[asyncio.Task] = None

    def get_opponent_ws(self, ws: WebSocket) -> Optional[WebSocket]:
        if ws == self.p1_ws:
            return self.p2_ws
        if ws == self.p2_ws:
            return self.p1_ws
        return None

    def role_for_ws(self, ws: WebSocket) -> Optional[int]:
        if ws == self.p1_ws:
            return self.p1_role
        if ws == self.p2_ws:
            return self.p2_role
        return None

    def uid_for_role(self, role: int) -> Optional[int]:
        if role == self.p1_role:
            return self.p1_uid
        if role == self.p2_role:
            return self.p2_uid
        return None


class RoomManager:
    def __init__(self):
        self.waiting_player = None  # Cola casual legacy: (ws, player_name, deck)
        self.ranked_queue = []      # Lista de dicts para matchmaking por ELO
        self.private_rooms = {}     # room_code -> dict
        self.pending_challenges = {}  # challenge_id -> dict

        self.rooms: dict[str, Room] = {}
        self.client_to_room: dict[WebSocket, Room] = {}

        # Sesiones conectadas por WebSocket
        self.ws_sessions: dict[WebSocket, dict] = {}
        self.user_sockets: dict[int, WebSocket] = {}

        self._ranked_worker_task: Optional[asyncio.Task] = None

    def ensure_ranked_worker(self):
        """Inicia la tarea periódica que empareja la cola Ranked si aún no está corriendo."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        if self._ranked_worker_task is None or self._ranked_worker_task.done():
            self._ranked_worker_task = loop.create_task(self._ranked_matchmaker_loop())

    def register_connection(self, ws: WebSocket):
        self.ws_sessions[ws] = {
            "user_id": None,
            "username": "Invitado",
            "authenticated": False,
        }

    def authenticate_ws(self, ws: WebSocket, token: str) -> tuple[bool, Optional[dict]]:
        payload = decode_access_token(token)
        if not payload:
            return False, None

        uid = int(payload["user_id"])
        db_name = get_username_by_id(uid)
        username = db_name or payload.get("username") or f"Jugador_{uid}"

        self.ws_sessions[ws] = {
            "user_id": uid,
            "username": username,
            "authenticated": True,
        }
        self.user_sockets[uid] = ws
        return True, self.ws_sessions[ws]

    def get_session(self, ws: WebSocket) -> dict:
        return self.ws_sessions.get(ws, {"user_id": None, "username": "Invitado", "authenticated": False})

    def get_user_realtime_status(self, user_id: int) -> dict:
        ws = self.user_sockets.get(int(user_id))
        if ws is None or ws not in self.ws_sessions:
            return {"online": False, "in_game": False}
        session = self.ws_sessions.get(ws, {})
        if session.get("user_id") != int(user_id):
            return {"online": False, "in_game": False}
        return {"online": True, "in_game": ws in self.client_to_room}

    def get_room(self, ws: WebSocket) -> Optional[Room]:
        return self.client_to_room.get(ws)

    def _clear_ws_waits(self, ws: WebSocket):
        """Remueve un WebSocket de todas las colas y salas privadas en espera."""
        if self.waiting_player and self.waiting_player[0] == ws:
            self.waiting_player = None

        self.ranked_queue = [entry for entry in self.ranked_queue if entry["ws"] != ws]

        codes_to_del = [code for code, info in self.private_rooms.items() if info["ws"] == ws]
        for code in codes_to_del:
            self.private_rooms.pop(code, None)

        ch_to_del = [cid for cid, ch in self.pending_challenges.items() if ch["from_ws"] == ws]
        for cid in ch_to_del:
            self.pending_challenges.pop(cid, None)

    async def _start_match(
        self,
        p1_ws: WebSocket,
        p1_name: str,
        p1_deck: list,
        p2_ws: WebSocket,
        p2_name: str,
        p2_deck: list,
        match_mode: str = "casual",
        p1_uid: Optional[int] = None,
        p2_uid: Optional[int] = None,
        p1_extra: Optional[dict] = None,
        p2_extra: Optional[dict] = None,
        room_code: Optional[str] = None,
    ) -> Room:
        self._clear_ws_waits(p1_ws)
        self._clear_ws_waits(p2_ws)

        room_id = str(uuid.uuid4())
        if random.choice([True, False]):
            p1_role, p2_role = 0, 1
        else:
            p1_role, p2_role = 1, 0

        room = Room(
            room_id=room_id,
            p1_ws=p1_ws,
            p2_ws=p2_ws,
            p1_role=p1_role,
            p2_role=p2_role,
            match_mode=match_mode,
            p1_uid=p1_uid,
            p2_uid=p2_uid,
        )
        self.rooms[room_id] = room
        self.client_to_room[p1_ws] = room
        self.client_to_room[p2_ws] = room

        logging.info(f"Partida encontrada ({match_mode}): Sala {room_id} | {p1_name} vs {p2_name}")

        game_seed = random.randint(1, 999999)

        msg_p1 = {
            "type": "MATCH_FOUND",
            "room_id": room_id,
            "match_mode": match_mode,
            "player_role": p1_role,
            "opponent_name": p2_name,
            "opponent_deck": p2_deck,
            "seed": game_seed,
        }
        msg_p2 = {
            "type": "MATCH_FOUND",
            "room_id": room_id,
            "match_mode": match_mode,
            "player_role": p2_role,
            "opponent_name": p1_name,
            "opponent_deck": p1_deck,
            "seed": game_seed,
        }
        if room_code:
            msg_p1["room_code"] = room_code
            msg_p2["room_code"] = room_code
        if p2_extra:
            msg_p1["opponent_elo"] = p2_extra.get("elo")
            msg_p1["opponent_rank"] = p2_extra.get("rango")
        if p1_extra:
            msg_p2["opponent_elo"] = p1_extra.get("elo")
            msg_p2["opponent_rank"] = p1_extra.get("rango")

        await send_message(p1_ws, msg_p1)
        await send_message(p2_ws, msg_p2)

        await send_message(p1_ws, {"type": "START_TURN", "active_player": 0})
        await send_message(p2_ws, {"type": "START_TURN", "active_player": 0})
        return room

    # --- COLA CASUAL LEGACY (JOIN_QUEUE) ---
    async def matchmake(self, ws: WebSocket, player_name: str, deck: list):
        if ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Ya estás dentro de una partida."})
            return None

        if self.waiting_player is None:
            logging.info(f"Jugador '{player_name}' esperando partida casual...")
            self.waiting_player = (ws, player_name, deck)
            return None

        if self.waiting_player[0] == ws:
            return None

        p1_ws, p1_name, p1_deck = self.waiting_player
        self.waiting_player = None

        s1 = self.get_session(p1_ws)
        s2 = self.get_session(ws)
        return await self._start_match(
            p1_ws, p1_name, p1_deck,
            ws, player_name, deck,
            match_mode="casual",
            p1_uid=s1.get("user_id"),
            p2_uid=s2.get("user_id"),
        )

    # --- SALAS PRIVADAS CON CÓDIGO (JWT O INVITADOS) ---
    def _generate_room_code(self, length: int = 6) -> str:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        for _ in range(25):
            code = "".join(random.choices(alphabet, k=length))
            if code not in self.private_rooms:
                return code
        return str(uuid.uuid4())[:6].upper()

    async def create_private_room(self, ws: WebSocket, player_name: str, deck: list):
        if ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Ya estás en una partida."})
            return

        self._clear_ws_waits(ws)
        session = self.get_session(ws)
        effective_name = session["username"] if session.get("authenticated") else (player_name or "Invitado")

        code = self._generate_room_code()
        self.private_rooms[code] = {
            "ws": ws,
            "user_id": session.get("user_id"),
            "player_name": effective_name,
            "deck": deck,
            "created_at": time.time(),
        }
        logging.info(f"Sala privada '{code}' creada por '{effective_name}'")
        await send_message(ws, {"type": "ROOM_CREATED", "room_code": code})

    async def join_private_room(self, ws: WebSocket, room_code: str, player_name: str, deck: list):
        if ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Ya estás en una partida."})
            return

        code_clean = (room_code or "").strip().upper()
        room_info = self.private_rooms.get(code_clean)
        if not room_info:
            await send_message(ws, {
                "type": "ERROR",
                "code": "ROOM_NOT_FOUND",
                "message": f"La sala '{code_clean}' no existe o ya comenzó."
            })
            return

        if room_info["ws"] == ws:
            await send_message(ws, {"type": "ERROR", "message": "No puedes unirte a tu propia sala."})
            return

        if room_info["ws"] not in self.ws_sessions:
            self.private_rooms.pop(code_clean, None)
            await send_message(ws, {"type": "ERROR", "code": "ROOM_NOT_FOUND", "message": "El creador de la sala se desconectó."})
            return

        self.private_rooms.pop(code_clean, None)
        session = self.get_session(ws)
        effective_name = session["username"] if session.get("authenticated") else (player_name or "Invitado")

        await self._start_match(
            room_info["ws"], room_info["player_name"], room_info["deck"],
            ws, effective_name, deck,
            match_mode="friendly",
            p1_uid=room_info.get("user_id"),
            p2_uid=session.get("user_id"),
            room_code=code_clean,
        )

    # --- DESAFÍO DIRECTO A AMIGO ONLINE ---
    async def challenge_friend(self, ws: WebSocket, friend_id: int, deck: list):
        session = self.get_session(ws)
        if not session.get("authenticated"):
            await send_message(ws, {"type": "ERROR", "code": "AUTH_REQUIRED", "message": "Inicia sesión para desafiar amigos."})
            return

        from_uid = int(session["user_id"])
        from_name = session["username"]
        try:
            target_uid = int(friend_id)
        except (TypeError, ValueError):
            await send_message(ws, {"type": "ERROR", "message": "ID de amigo inválido."})
            return

        if target_uid == from_uid:
            await send_message(ws, {"type": "ERROR", "message": "No puedes desafiarte a ti mismo."})
            return

        if not are_friends(from_uid, target_uid):
            await send_message(ws, {"type": "ERROR", "message": "Solo puedes desafiar a jugadores de tu lista de amigos."})
            return

        target_ws = self.user_sockets.get(target_uid)
        if target_ws is None or target_ws not in self.ws_sessions:
            await send_message(ws, {"type": "ERROR", "message": "Tu amigo no está conectado en este momento."})
            return

        if target_ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Tu amigo se encuentra actualmente en otra partida."})
            return

        if ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Ya estás dentro de una partida."})
            return

        challenge_id = str(uuid.uuid4())[:8]
        self.pending_challenges[challenge_id] = {
            "id": challenge_id,
            "from_ws": ws,
            "from_uid": from_uid,
            "from_username": from_name,
            "from_deck": deck,
            "to_uid": target_uid,
            "created_at": time.time(),
        }

        await send_message(ws, {
            "type": "CHALLENGE_SENT",
            "challenge_id": challenge_id,
            "to_user_id": target_uid,
        })
        await send_message(target_ws, {
            "type": "CHALLENGE_RECEIVED",
            "challenge_id": challenge_id,
            "from_user_id": from_uid,
            "from_username": from_name,
        })

    async def accept_challenge(self, ws: WebSocket, challenge_id: str, deck: list):
        session = self.get_session(ws)
        if not session.get("authenticated"):
            await send_message(ws, {"type": "ERROR", "code": "AUTH_REQUIRED", "message": "Sesión requerida."})
            return

        my_uid = int(session["user_id"])
        ch = self.pending_challenges.get(challenge_id)
        if not ch or ch["to_uid"] != my_uid:
            await send_message(ws, {"type": "ERROR", "message": "El desafío ya expiró o no existe."})
            return

        from_ws = ch["from_ws"]
        if from_ws not in self.ws_sessions or from_ws in self.client_to_room:
            self.pending_challenges.pop(challenge_id, None)
            await send_message(ws, {"type": "ERROR", "message": "El retador ya no está disponible."})
            return

        self.pending_challenges.pop(challenge_id, None)
        await self._start_match(
            from_ws, ch["from_username"], ch["from_deck"],
            ws, session["username"], deck,
            match_mode="friendly",
            p1_uid=ch["from_uid"],
            p2_uid=my_uid,
        )

    async def decline_challenge(self, ws: WebSocket, challenge_id: str):
        session = self.get_session(ws)
        ch = self.pending_challenges.get(challenge_id)
        if not ch:
            return
        if session.get("authenticated") and int(session["user_id"]) != ch["to_uid"]:
            return

        self.pending_challenges.pop(challenge_id, None)
        if ch["from_ws"] in self.ws_sessions:
            await send_message(ch["from_ws"], {
                "type": "CHALLENGE_DECLINED",
                "challenge_id": challenge_id,
                "by_username": session.get("username", "Jugador"),
            })

    # --- MATCHMAKING COMPETITIVO (JOIN_RANKED) ---
    @staticmethod
    def _elo_tolerance(elapsed_seconds: float) -> Optional[int]:
        if elapsed_seconds >= RANKED_OPEN_AFTER_SECONDS:
            return None  # Sin restricción
        steps = int(elapsed_seconds // RANKED_STEP_SECONDS)
        return RANKED_BASE_RANGE + steps * RANKED_STEP_ELO

    async def join_ranked(self, ws: WebSocket, deck: list):
        session = self.get_session(ws)
        if not session.get("authenticated"):
            await send_message(ws, {
                "type": "ERROR",
                "code": "AUTH_REQUIRED",
                "message": "Debes iniciar sesión con tu cuenta para jugar Ranked.",
            })
            return

        if ws in self.client_to_room:
            await send_message(ws, {"type": "ERROR", "message": "Ya estás dentro de una partida."})
            return

        self._clear_ws_waits(ws)
        uid = int(session["user_id"])
        stats = get_or_create_season_stats(uid)

        entry = {
            "ws": ws,
            "user_id": uid,
            "username": session["username"],
            "deck": deck,
            "elo": int(stats["elo"]),
            "rango": stats["rango"],
            "joined_at": time.time(),
        }
        self.ranked_queue.append(entry)
        self.ensure_ranked_worker()

        logging.info(f"Jugador '{entry['username']}' ({entry['elo']} ELO) entró a cola Ranked.")
        await send_message(ws, {
            "type": "RANKED_QUEUE_STATUS",
            "elapsed": 0,
            "search_range": RANKED_BASE_RANGE,
            "elo": entry["elo"],
            "rango": entry["rango"],
        })

        # Intento inmediato por si ya hay un rival compatible
        await self.try_ranked_matchmake()

    async def try_ranked_matchmake(self):
        # Limpiar conexiones caídas
        self.ranked_queue = [
            e for e in self.ranked_queue
            if e["ws"] in self.ws_sessions and e["ws"] not in self.client_to_room
        ]

        if len(self.ranked_queue) < 2:
            return

        now = time.time()
        matched_pairs = []
        used_indices = set()

        for i in range(len(self.ranked_queue)):
            if i in used_indices:
                continue
            a = self.ranked_queue[i]
            tol_a = self._elo_tolerance(now - a["joined_at"])

            best_j = None
            best_diff = None

            for j in range(i + 1, len(self.ranked_queue)):
                if j in used_indices:
                    continue
                b = self.ranked_queue[j]
                if a["user_id"] == b["user_id"]:
                    continue

                tol_b = self._elo_tolerance(now - b["joined_at"])
                diff = abs(a["elo"] - b["elo"])

                compatible = True
                if tol_a is not None and diff > tol_a:
                    compatible = False
                if tol_b is not None and diff > tol_b:
                    compatible = False

                if compatible and (best_diff is None or diff < best_diff):
                    best_diff = diff
                    best_j = j

            if best_j is not None:
                used_indices.add(i)
                used_indices.add(best_j)
                matched_pairs.append((a, self.ranked_queue[best_j]))

        if used_indices:
            self.ranked_queue = [
                e for idx, e in enumerate(self.ranked_queue) if idx not in used_indices
            ]

        for a, b in matched_pairs:
            await self._start_match(
                a["ws"], a["username"], a["deck"],
                b["ws"], b["username"], b["deck"],
                match_mode="ranked",
                p1_uid=a["user_id"],
                p2_uid=b["user_id"],
                p1_extra={"elo": a["elo"], "rango": a["rango"]},
                p2_extra={"elo": b["elo"], "rango": b["rango"]},
            )

    async def _ranked_matchmaker_loop(self):
        try:
            while True:
                await asyncio.sleep(1.5)
                if not self.ranked_queue:
                    continue
                await self.try_ranked_matchmake()

                # Notificar ampliación de búsqueda a quienes siguen esperando
                now = time.time()
                for entry in list(self.ranked_queue):
                    elapsed = int(now - entry["joined_at"])
                    tol = self._elo_tolerance(elapsed)
                    await send_message(entry["ws"], {
                        "type": "RANKED_QUEUE_STATUS",
                        "elapsed": elapsed,
                        "search_range": tol if tol is not None else "Abierto",
                        "elo": entry["elo"],
                        "rango": entry["rango"],
                    })
        except asyncio.CancelledError:
            return

    # --- CONSENSO DE RESULTADO Y ACTUALIZACIÓN DE ELO ---
    async def handle_match_result(self, ws: WebSocket, winner_role_raw):
        room = self.client_to_room.get(ws)
        if not room or room.finished:
            return

        try:
            winner_role = int(winner_role_raw)
        except (TypeError, ValueError):
            return
        if winner_role not in (0, 1):
            return

        if room.match_mode != "ranked":
            # Partidas amistosas o casuales no alteran ELO: solo liberar sala limpiamente
            self._close_room_cleanly(room)
            return

        room.reports[ws] = winner_role

        # Verificar si ambos jugadores ya reportaron
        if room.p1_ws in room.reports and room.p2_ws in room.reports:
            r1 = room.reports[room.p1_ws]
            r2 = room.reports[room.p2_ws]
            if room.consensus_task and not room.consensus_task.done():
                room.consensus_task.cancel()

            if r1 == r2:
                await self._finalize_ranked_room(room, winner_role=r1, reason="consensus")
            else:
                # Reporte contradictorio: bloquear actualización de ELO por seguridad
                room.finished = True
                self._close_room_cleanly(room)
                conflict_msg = {
                    "type": "RANKED_CONFLICT",
                    "message": "Los reportes de victoria no coinciden. No se aplicaron cambios de ELO.",
                }
                await send_message(room.p1_ws, conflict_msg)
                await send_message(room.p2_ws, conflict_msg)
                logging.warning(f"Conflicto de MATCH_RESULT en sala ranked {room.room_id}: {r1} vs {r2}")
            return

        # Solo 1 reporte recibido: iniciar timer breve de consenso
        if room.consensus_task is None or room.consensus_task.done():
            try:
                loop = asyncio.get_running_loop()
                room.consensus_task = loop.create_task(self._wait_consensus_timeout(room))
            except RuntimeError:
                # Fallback sin loop activo en tests síncronos
                pass

    async def _wait_consensus_timeout(self, room: Room):
        try:
            await asyncio.sleep(CONSENSUS_TIMEOUT_SECONDS)
            if room.finished:
                return

            p1_connected = room.p1_ws in self.ws_sessions
            p2_connected = room.p2_ws in self.ws_sessions

            if p1_connected and not p2_connected:
                winner_role = room.p1_role
            elif p2_connected and not p1_connected:
                winner_role = room.p2_role
            elif len(room.reports) == 1:
                winner_role = next(iter(room.reports.values()))
            else:
                return

            await self._finalize_ranked_room(room, winner_role=winner_role, reason="timeout")
        except asyncio.CancelledError:
            return

    async def _finalize_ranked_room(self, room: Room, winner_role: int, reason: str = "consensus"):
        if room.finished:
            return
        room.finished = True

        if room.consensus_task and not room.consensus_task.done():
            room.consensus_task.cancel()

        loser_role = 1 - winner_role
        winner_uid = room.uid_for_role(winner_role)
        loser_uid = room.uid_for_role(loser_role)

        if winner_uid is not None and loser_uid is not None:
            result = record_ranked_match_result(winner_uid, loser_uid)
            winner_ws = room.p1_ws if room.p1_role == winner_role else room.p2_ws
            loser_ws = room.p1_ws if room.p1_role == loser_role else room.p2_ws

            w_data = result["winner"]
            l_data = result["loser"]

            logging.info(
                f"Ranked {room.room_id} ({reason}) finalizada | "
                f"Ganador uid={winner_uid} ({w_data['elo']}, {w_data['delta']:+d}) | "
                f"Perdedor uid={loser_uid} ({l_data['elo']}, {l_data['delta']:+d})"
            )

            if winner_ws in self.ws_sessions:
                await send_message(winner_ws, {
                    "type": "RANKED_UPDATED",
                    "won": True,
                    "reason": reason,
                    **w_data,
                })
            if loser_ws in self.ws_sessions:
                await send_message(loser_ws, {
                    "type": "RANKED_UPDATED",
                    "won": False,
                    "reason": reason,
                    **l_data,
                })

        self._close_room_cleanly(room)

    def _close_room_cleanly(self, room: Room):
        room.finished = True
        self.rooms.pop(room.room_id, None)
        if self.client_to_room.get(room.p1_ws) == room:
            self.client_to_room.pop(room.p1_ws, None)
        if self.client_to_room.get(room.p2_ws) == room:
            self.client_to_room.pop(room.p2_ws, None)

    async def handle_disconnect(self, ws: WebSocket):
        self._clear_ws_waits(ws)

        session = self.ws_sessions.pop(ws, None)
        if session and session.get("user_id") is not None:
            uid = int(session["user_id"])
            if self.user_sockets.get(uid) == ws:
                self.user_sockets.pop(uid, None)

        room = self.client_to_room.get(ws)
        if room:
            opponent_ws = room.get_opponent_ws(ws)

            # Si es partida ranked aún no finalizada y el oponente sigue conectado
            if room.match_mode == "ranked" and not room.finished:
                if opponent_ws and opponent_ws in self.ws_sessions:
                    await send_message(opponent_ws, {"type": "OPPONENT_DISCONNECTED"})
                    opp_role = room.role_for_ws(opponent_ws)
                    # Si el desconectado no reportó o reconoció derrota, gana quien permanece conectado de inmediato
                    if ws not in room.reports or room.reports.get(ws) == opp_role or opponent_ws in room.reports:
                        winner_role = room.reports.get(opponent_ws, opp_role)
                        if winner_role is not None:
                            await self._finalize_ranked_room(room, winner_role=winner_role, reason="opponent_disconnected")
                            return
                    # Si quien se desconectó ya había enviado reporte reclamando victoria, esperar breve consenso del rival
                    return
                else:
                    self._close_room_cleanly(room)
                    return

            # Sala casual/amistosa (o ya finalizada)
            if not room.finished and opponent_ws and opponent_ws in self.ws_sessions:
                await send_message(opponent_ws, {"type": "OPPONENT_DISCONNECTED"})

            self._close_room_cleanly(room)
            logging.info(f"Sala {room.room_id} cerrada por desconexión.")


room_manager = RoomManager()


async def send_message(ws: WebSocket, msg_dict: dict):
    try:
        await ws.send_json(msg_dict)
    except Exception as e:
        logging.error(f"Error al enviar mensaje WebSocket: {e}")


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    client_host = websocket.client.host if websocket.client else "desconocido"
    room_manager.register_connection(websocket)
    logging.info(f"Nueva conexión WebSocket desde {client_host}")

    # Autenticar si envió ?token= en la URL de conexión
    query_token = websocket.query_params.get("token") if hasattr(websocket, "query_params") else None
    if query_token:
        ok, session = room_manager.authenticate_ws(websocket, query_token)
        if ok and session:
            await send_message(websocket, {
                "type": "AUTH_OK",
                "user_id": session["user_id"],
                "username": session["username"],
            })
        else:
            await send_message(websocket, {
                "type": "AUTH_ERROR",
                "message": "Token JWT inválido o expirado.",
            })

    try:
        while True:
            raw_data = await websocket.receive_text()
            try:
                msg = json.loads(raw_data)
            except json.JSONDecodeError:
                logging.error(f"JSON inválido desde {client_host}")
                continue

            msg_type = msg.get("type")

            if msg_type == "AUTH":
                ok, session = room_manager.authenticate_ws(websocket, msg.get("token", ""))
                if ok and session:
                    await send_message(websocket, {
                        "type": "AUTH_OK",
                        "user_id": session["user_id"],
                        "username": session["username"],
                    })
                else:
                    await send_message(websocket, {
                        "type": "AUTH_ERROR",
                        "message": "Token JWT inválido o expirado.",
                    })

            elif msg_type == "JOIN_QUEUE":
                session = room_manager.get_session(websocket)
                pname = session["username"] if session.get("authenticated") else msg.get("player_name", "Desconocido")
                await room_manager.matchmake(
                    websocket,
                    pname,
                    msg.get("deck", [])
                )

            elif msg_type == "JOIN_RANKED":
                await room_manager.join_ranked(websocket, msg.get("deck", []))

            elif msg_type == "CREATE_ROOM":
                await room_manager.create_private_room(
                    websocket,
                    msg.get("player_name", "Invitado"),
                    msg.get("deck", []),
                )

            elif msg_type == "JOIN_ROOM":
                await room_manager.join_private_room(
                    websocket,
                    msg.get("room_code", ""),
                    msg.get("player_name", "Invitado"),
                    msg.get("deck", []),
                )

            elif msg_type == "CHALLENGE_FRIEND":
                await room_manager.challenge_friend(
                    websocket,
                    msg.get("friend_id"),
                    msg.get("deck", []),
                )

            elif msg_type == "ACCEPT_CHALLENGE":
                await room_manager.accept_challenge(
                    websocket,
                    msg.get("challenge_id", ""),
                    msg.get("deck", []),
                )

            elif msg_type == "DECLINE_CHALLENGE":
                await room_manager.decline_challenge(
                    websocket,
                    msg.get("challenge_id", ""),
                )

            elif msg_type == "CANCEL_WAIT":
                room_manager._clear_ws_waits(websocket)
                await send_message(websocket, {"type": "WAIT_CANCELLED"})

            elif msg_type == "MATCH_RESULT":
                await room_manager.handle_match_result(websocket, msg.get("winner_role"))

            elif msg_type in ("GAME_ACTION", "END_TURN"):
                room = room_manager.get_room(websocket)
                if room:
                    opponent_ws = room.get_opponent_ws(websocket)
                    if msg_type == "GAME_ACTION":
                        relay_msg = {
                            "type": "OPPONENT_ACTION",
                            "action": msg.get("action"),
                            "data": msg.get("data"),
                        }
                    else:
                        relay_msg = msg  # END_TURN

                    if opponent_ws:
                        await send_message(opponent_ws, relay_msg)

    except WebSocketDisconnect:
        logging.info(f"Cliente WebSocket desconectado: {client_host}")
    except Exception as e:
        logging.warning(f"Desconexión abrupta de {client_host}: {e}")
    finally:
        await room_manager.handle_disconnect(websocket)
