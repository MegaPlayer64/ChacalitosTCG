import threading
import json
import logging
import ssl
from urllib.parse import quote
from kivy.clock import Clock
from websockets.sync.client import connect as ws_connect
from websockets.exceptions import ConnectionClosed
try:
    import certifi
except ImportError:
    certifi = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

DEFAULT_WS_URL = "wss://api.bohrstudy.cl/ws"


class OnlineController:
    def __init__(self):
        self.ws = None
        self.connected = False
        self.authenticated = False
        self.user_id = None
        self._listen_thread_handle = None
        self.player_name = "Jugador"
        self.auth_token = None
        self.match_mode = "casual"
        self.last_ranked_update = None

        # Callbacks para la UI (existentes + nuevos)
        self.on_connected = None
        self.on_connect_error = None
        self.on_auth_ok = None
        self.on_auth_error = None
        self.on_match_found = None
        self.on_opponent_action = None
        self.on_start_turn = None
        self.on_disconnect = None

        self.on_room_created = None
        self.on_challenge_sent = None
        self.on_challenge_received = None
        self.on_challenge_declined = None
        self.on_ranked_status = None
        self.on_ranked_updated = None
        self.on_ranked_conflict = None
        self.on_wait_cancelled = None
        self.on_error = None
        self.on_desync = None
        self.on_opponent_reconnecting = None
        self.on_opponent_reconnected = None
        self.on_reconnected = None

    @staticmethod
    def build_ws_url(server_input: str) -> str:
        """Normaliza la entrada del usuario a una URL WebSocket válida."""
        url = (server_input or "").strip().rstrip("/")
        if not url:
            return DEFAULT_WS_URL
        if url.startswith("https://"):
            url = "wss://" + url[len("https://"):]
        elif url.startswith("http://"):
            url = "ws://" + url[len("http://"):]
        elif not url.startswith(("ws://", "wss://")):
            if url.startswith(("127.", "192.168.", "10.", "localhost")):
                url = f"ws://{url}"
            else:
                url = f"wss://{url}"

        if not url.endswith("/ws"):
            url = f"{url}/ws"
        return url

    @staticmethod
    def build_http_url(server_input: str) -> str:
        """Convierte una URL WS/HTTP/Host ingresada en su equivalente base HTTP/HTTPS para REST."""
        url = (server_input or "").strip().rstrip("/")
        if not url:
            return "https://api.bohrstudy.cl"
        if url.endswith("/ws"):
            url = url[:-3]
        if url.startswith("wss://"):
            url = "https://" + url[len("wss://"):]
        elif url.startswith("ws://"):
            url = "http://" + url[len("ws://"):]
        elif not url.startswith(("http://", "https://")):
            if url.startswith(("127.", "192.168.", "10.", "localhost")):
                url = f"http://{url}"
            else:
                url = f"https://{url}"
        return url.rstrip("/")

    def connect(self, server_url: str, player_name: str, auth_token: str = None):
        """Conecta al servidor WebSocket en segundo plano, enviando auth_token JWT si existe."""
        if self.connected:
            logging.warning("Ya estás conectado.")
            return

        base_ws_url = self.build_ws_url(server_url)
        self.player_name = player_name
        self.auth_token = auth_token
        self.authenticated = False
        self.user_id = None

        connect_url = f"{base_ws_url}?token={quote(auth_token)}" if auth_token else base_ws_url

        def _connect_task():
            try:
                ws_kwargs = {"open_timeout": 10.0, "ping_interval": 20, "ping_timeout": 20}
                if connect_url.startswith("wss://"):
                    if certifi is not None:
                        ws_kwargs["ssl"] = ssl.create_default_context(cafile=certifi.where())
                    else:
                        ws_kwargs["ssl"] = ssl.create_default_context()
                self.ws = ws_connect(connect_url, **ws_kwargs)
                self.connected = True
                logging.info(f"Conectado por WebSocket a {base_ws_url} como {player_name}")

                if auth_token:
                    # Respaldo explícito en mensaje inicial AUTH con versión del cliente
                    self._send_raw({
                        "type": "AUTH",
                        "token": auth_token,
                        "client_version": "0.2.0-beta",
                    })

                if self.on_connected:
                    Clock.schedule_once(lambda dt: self.on_connected(), 0)

                self._listen_thread_handle = threading.Thread(target=self._listen_thread, daemon=True)
                self._listen_thread_handle.start()

            except Exception as e:
                logging.error(f"Error al conectar WebSocket ({base_ws_url}): {e}")
                self.connected = False
                self.ws = None
                if self.on_connect_error:
                    err_msg = str(e)
                    Clock.schedule_once(lambda dt: self.on_connect_error(err_msg), 0)

        threading.Thread(target=_connect_task, daemon=True).start()

    def join_matchmaking(self, deck):
        """Envía solicitud para buscar partida casual (legacy JOIN_QUEUE)."""
        if not self.connected:
            logging.error("No se puede buscar partida: No conectado.")
            return

        self._send_raw({
            "type": "JOIN_QUEUE",
            "player_name": self.player_name,
            "deck": deck,
        })

    def join_ranked(self, deck):
        """Entra a la cola competitiva emparejada por ELO."""
        if not self.connected:
            logging.error("No se puede buscar Ranked: No conectado.")
            return
        self._send_raw({
            "type": "JOIN_RANKED",
            "deck": deck,
        })

    def create_room(self, deck):
        """Crea una sala privada con código para partida amistosa."""
        if not self.connected:
            return
        self._send_raw({
            "type": "CREATE_ROOM",
            "player_name": self.player_name,
            "deck": deck,
        })

    def join_room(self, room_code: str, deck):
        """Se une a una sala privada mediante código."""
        if not self.connected:
            return
        self._send_raw({
            "type": "JOIN_ROOM",
            "room_code": (room_code or "").strip().upper(),
            "player_name": self.player_name,
            "deck": deck,
        })

    def challenge_friend(self, friend_id: int, deck):
        """Envía un desafío amistoso directo a un amigo online."""
        if not self.connected:
            return
        self._send_raw({
            "type": "CHALLENGE_FRIEND",
            "friend_id": int(friend_id),
            "deck": deck,
        })

    def accept_challenge(self, challenge_id: str, deck):
        """Acepta un desafío amistoso recibido."""
        if not self.connected:
            return
        self._send_raw({
            "type": "ACCEPT_CHALLENGE",
            "challenge_id": challenge_id,
            "deck": deck,
        })

    def decline_challenge(self, challenge_id: str):
        """Rechaza un desafío amistoso recibido."""
        if not self.connected:
            return
        self._send_raw({
            "type": "DECLINE_CHALLENGE",
            "challenge_id": challenge_id,
        })

    def cancel_wait(self):
        """Cancela búsqueda en cola o sala privada en espera."""
        if not self.connected:
            return
        self._send_raw({"type": "CANCEL_WAIT"})

    def report_match_result(self, winner_role: int):
        """Notifica al servidor el rol ganador (0 o 1) al finalizar la partida."""
        if not self.connected:
            return
        self._send_raw({
            "type": "MATCH_RESULT",
            "winner_role": int(winner_role),
        })

    def send_surrender(self):
        """Notifica al servidor que el jugador local se rinde (válido en cualquier turno)."""
        if not self.connected:
            return
        self._send_raw({"type": "SURRENDER"})

    def send_action(self, action_type, payload_data, state_hash: str = None):
        """Envía una acción de juego al servidor."""
        if not self.connected:
            return

        if action_type == "END_TURN":
            msg = {"type": "END_TURN"}
            if state_hash:
                msg["state_hash"] = str(state_hash)[:64]
        else:
            msg = {
                "type": "GAME_ACTION",
                "action": action_type,
                "data": payload_data,
            }
        self._send_raw(msg)

    def _send_raw(self, msg_dict):
        if not self.ws or not self.connected:
            return
        try:
            self.ws.send(json.dumps(msg_dict))
        except Exception as e:
            logging.error(f"Error al enviar datos WebSocket: {e}")
            self.disconnect()

    def _listen_thread(self):
        """Hilo dedicado a escuchar mensajes WebSocket del servidor."""
        try:
            while self.connected and self.ws:
                raw_msg = self.ws.recv()
                if raw_msg is None:
                    break
                try:
                    msg = json.loads(raw_msg)
                    self._handle_message(msg)
                except json.JSONDecodeError:
                    logging.error("Recibido JSON inválido del servidor.")
        except ConnectionClosed:
            logging.info("Conexión WebSocket cerrada por el servidor.")
        except Exception as e:
            if self.connected:
                logging.error(f"Conexión WebSocket perdida: {e}")
        finally:
            was_connected = self.connected
            self.disconnect()
            if was_connected and self.on_disconnect:
                Clock.schedule_once(lambda dt: self.on_disconnect(), 0)

    def _handle_message(self, msg):
        """Redirige el mensaje al callback correspondiente en el hilo principal de Kivy."""
        msg_type = msg.get("type")

        if msg_type == "AUTH_OK":
            self.authenticated = True
            self.user_id = msg.get("user_id")
            if msg.get("username"):
                self.player_name = msg["username"]
            if msg.get("version_mismatch") and self.on_error:
                srv_v = msg.get("server_version", "?")
                warn_msg = {
                    "type": "ERROR",
                    "code": "VERSION_MISMATCH",
                    "message": f"Tu cliente (0.2.0-beta) difiere del servidor ({srv_v}). Actualiza para evitar errores.",
                }
                logging.warning(warn_msg["message"])
                Clock.schedule_once(lambda dt: self.on_error(warn_msg), 0)
            if self.on_auth_ok:
                Clock.schedule_once(lambda dt: self.on_auth_ok(msg), 0)

        elif msg_type == "AUTH_ERROR":
            self.authenticated = False
            if self.on_auth_error:
                Clock.schedule_once(lambda dt: self.on_auth_error(msg), 0)

        elif msg_type == "MATCH_FOUND":
            self.match_mode = msg.get("match_mode", "casual")
            self.last_ranked_update = None
            if self.on_match_found:
                Clock.schedule_once(lambda dt: self.on_match_found(msg), 0)

        elif msg_type in ("OPPONENT_ACTION", "END_TURN"):
            if self.on_opponent_action:
                Clock.schedule_once(lambda dt: self.on_opponent_action(msg), 0)

        elif msg_type == "START_TURN":
            if self.on_start_turn:
                Clock.schedule_once(lambda dt: self.on_start_turn(msg), 0)

        elif msg_type == "OPPONENT_DISCONNECTED":
            if self.on_disconnect:
                Clock.schedule_once(lambda dt: self.on_disconnect(msg), 0)

        elif msg_type == "ROOM_CREATED":
            if self.on_room_created:
                Clock.schedule_once(lambda dt: self.on_room_created(msg), 0)

        elif msg_type == "CHALLENGE_SENT":
            if self.on_challenge_sent:
                Clock.schedule_once(lambda dt: self.on_challenge_sent(msg), 0)

        elif msg_type == "CHALLENGE_RECEIVED":
            if self.on_challenge_received:
                Clock.schedule_once(lambda dt: self.on_challenge_received(msg), 0)

        elif msg_type == "CHALLENGE_DECLINED":
            if self.on_challenge_declined:
                Clock.schedule_once(lambda dt: self.on_challenge_declined(msg), 0)

        elif msg_type == "RANKED_QUEUE_STATUS":
            if self.on_ranked_status:
                Clock.schedule_once(lambda dt: self.on_ranked_status(msg), 0)

        elif msg_type == "RANKED_UPDATED":
            self.last_ranked_update = msg
            if self.on_ranked_updated:
                Clock.schedule_once(lambda dt: self.on_ranked_updated(msg), 0)

        elif msg_type == "RANKED_CONFLICT":
            if self.on_ranked_conflict:
                Clock.schedule_once(lambda dt: self.on_ranked_conflict(msg), 0)

        elif msg_type == "OPPONENT_RECONNECTING":
            logging.warning(f"El oponente perdió conexión. Esperando reconexión ({msg.get('seconds', 20)}s)...")
            if self.on_opponent_reconnecting:
                Clock.schedule_once(lambda dt: self.on_opponent_reconnecting(msg), 0)

        elif msg_type == "OPPONENT_RECONNECTED":
            logging.info("El oponente se reconectó a la partida.")
            if self.on_opponent_reconnected:
                Clock.schedule_once(lambda dt: self.on_opponent_reconnected(msg), 0)

        elif msg_type == "RECONNECTED":
            logging.info("Reconectado a la partida en curso.")
            if self.on_reconnected:
                Clock.schedule_once(lambda dt: self.on_reconnected(msg), 0)

        elif msg_type == "STATE_DESYNC":
            logging.warning(f"Desincronización reportada por el servidor: {msg.get('message', '')}")
            if self.on_desync:
                Clock.schedule_once(lambda dt: self.on_desync(msg), 0)

        elif msg_type == "WAIT_CANCELLED":
            if self.on_wait_cancelled:
                Clock.schedule_once(lambda dt: self.on_wait_cancelled(msg), 0)

        elif msg_type == "ERROR":
            code = msg.get("code", "")
            friendly_defaults = {
                "INVALID_DECK": "Tu mazo no cumple los requisitos para este modo.",
                "NOT_YOUR_TURN": "Acción rechazada: no es tu turno.",
                "RATE_LIMITED": "Estás enviando acciones demasiado rápido. Espera un momento.",
                "PAYLOAD_TOO_LARGE": "El mensaje enviado excede el tamaño máximo permitido.",
            }
            if code in friendly_defaults and not msg.get("message"):
                msg = {**msg, "message": friendly_defaults[code]}
            logging.warning(f"Error del servidor ({code or 'ERROR'}): {msg.get('message', '')}")
            if self.on_error:
                Clock.schedule_once(lambda dt: self.on_error(msg), 0)

    def disconnect(self):
        """Cierra el WebSocket y limpia el estado."""
        self.connected = False
        self.authenticated = False
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
            self.ws = None
        logging.info("Desconectado del servidor WebSocket.")
