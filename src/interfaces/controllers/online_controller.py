import threading
import json
import logging
from urllib.parse import quote
from kivy.clock import Clock
from websockets.sync.client import connect as ws_connect
from websockets.exceptions import ConnectionClosed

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
                self.ws = ws_connect(connect_url, open_timeout=10.0, ping_interval=20, ping_timeout=20)
                self.connected = True
                logging.info(f"Conectado por WebSocket a {base_ws_url} como {player_name}")

                if auth_token:
                    # Respaldo explícito en mensaje inicial AUTH
                    self._send_raw({"type": "AUTH", "token": auth_token})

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

    def send_action(self, action_type, payload_data):
        """Envía una acción de juego al servidor."""
        if not self.connected:
            return

        if action_type == "END_TURN":
            msg = {"type": "END_TURN"}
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

        elif msg_type == "WAIT_CANCELLED":
            if self.on_wait_cancelled:
                Clock.schedule_once(lambda dt: self.on_wait_cancelled(msg), 0)

        elif msg_type == "ERROR":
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
