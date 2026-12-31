"""
Módulo de Sincronización y Autenticación en la Nube (CloudSyncManager).

Permite autenticación remota (/api/login y /api/register) y sincronización
bidireccional Offline-First (/api/sync) de perfiles de usuario en Chacalitos TCG.
"""

import time
import threading
import requests
from src.infrastructure.path_manager import PathManager

DEFAULT_SERVER_URL = "https://api.bohrstudy.cl"


class CloudSyncManager:
    SERVER_URL = DEFAULT_SERVER_URL
    TIMEOUT = 5
    _sync_timer = None
    _sync_lock = threading.Lock()

    @classmethod
    def sync_profile_debounced(cls, delay: float = 2.0):
        """Programa una sincronización en la nube en segundo plano con debounce."""
        def _run():
            with cls._sync_lock:
                cls._sync_timer = None
            if cls.is_logged_in():
                cls.sync_profile()

        with cls._sync_lock:
            if cls._sync_timer is not None:
                cls._sync_timer.cancel()
            timer = threading.Timer(delay, _run)
            timer.daemon = True
            cls._sync_timer = timer
            timer.start()

    @classmethod
    def set_server_url(cls, url: str):
        """Permite modificar dinámicamente la URL del servidor."""
        cls.SERVER_URL = url.rstrip("/")

    @classmethod
    def is_logged_in(cls) -> bool:
        """Verifica si el usuario actual tiene un auth_token guardado."""
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        token = profile_data.get("auth_token")
        return bool(token)

    @classmethod
    def get_auth_token(cls):
        """Retorna el auth_token JWT guardado o None si no existe."""
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        return profile_data.get("auth_token")

    @classmethod
    def get_current_user_id(cls):
        """Retorna el user_id del perfil local o None."""
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        return profile_data.get("user_id")

    @classmethod
    def get_current_user(cls) -> str:
        """Retorna el nombre de usuario de la sesión activa o 'Invitado'."""
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        if profile_data.get("auth_token"):
            return profile_data.get("username", "Jugador")
        return "Invitado"

    @classmethod
    def login(cls, username: str, password: str) -> dict:
        """Inicia sesión contra el servidor remoto."""
        return cls.login_or_register(username, password, register=False)

    @classmethod
    def register(cls, username: str, password: str) -> dict:
        """Registra una nueva cuenta en el servidor remoto."""
        return cls.login_or_register(username, password, register=True)

    @classmethod
    def login_or_register(cls, username: str, password: str, register: bool = False) -> dict:
        """
        Ejecuta la solicitud de login o registro contra el backend FastAPI.
        Actualiza el archivo de perfil local con el token y datos del usuario si tiene éxito.
        """
        username_clean = str(username).strip()
        if not username_clean or not password:
            return {"success": False, "error": "Usuario y contraseña no pueden estar vacíos."}

        endpoint = "/api/register" if register else "/api/login"
        url = f"{cls.SERVER_URL}{endpoint}"

        try:
            res = requests.post(
                url,
                json={"username": username_clean, "password": password},
                timeout=cls.TIMEOUT
            )
            if res.status_code == 200:
                data = res.json()
                profile_path = PathManager.get_user_profile_path()
                profile_data = PathManager.load_json(profile_path)

                profile_data["auth_token"] = data.get("token")
                profile_data["user_id"] = data.get("user_id")
                profile_data["username"] = data.get("username", username_clean)

                PathManager.save_profile_atomic(profile_path, profile_data, trigger_sync=False)

                # Intentar sincronizar inmediatamente después de iniciar sesión
                cls.sync_profile()

                return {"success": True, "data": data, "username": profile_data["username"]}

            try:
                error_detail = res.json().get("detail", f"Error {res.status_code} del servidor")
            except Exception:
                error_detail = f"Error {res.status_code} del servidor"
            return {"success": False, "error": error_detail}

        except requests.exceptions.ConnectionError:
            return {
                "success": False,
                "error": f"No se pudo conectar con el servidor ({cls.SERVER_URL}). Comprueba tu red o juega en modo offline."
            }
        except requests.exceptions.Timeout:
            return {"success": False, "error": "El servidor tardó demasiado en responder (Tiempo de espera agotado)."}
        except Exception as e:
            return {"success": False, "error": f"Fallo de conexión: {e}"}

    @classmethod
    def logout(cls) -> bool:
        """Cierra la sesión local borrando el auth_token y el user_id del perfil."""
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        profile_data["auth_token"] = None
        profile_data["user_id"] = None
        return PathManager.save_profile_atomic(profile_path, profile_data, trigger_sync=False)

    @classmethod
    def sync_profile(cls) -> dict:
        """
        Sincronización Offline-First bidireccional basada en timestamps:
        - Si la nube tiene last_synced mayor: Descarga y actualiza el perfil local.
        - Si el perfil local tiene last_synced mayor o igual: Sube la copia local al servidor.
        """
        profile_path = PathManager.get_user_profile_path()
        profile_data = PathManager.load_json(profile_path)
        token = profile_data.get("auth_token")

        if not token:
            return {"success": False, "synced": False, "message": "Sin sesión activa. Modo local."}

        headers = {"Authorization": f"Bearer {token}"}
        url_sync = f"{cls.SERVER_URL}/api/sync"

        try:
            # 1. Consultar estado en la nube
            res = requests.get(url_sync, headers=headers, timeout=cls.TIMEOUT)
            if res.status_code == 401:
                # Token expirado o inválido
                cls.logout()
                return {"success": False, "synced": False, "message": "Sesión expirada. Inicia sesión nuevamente."}

            if res.status_code != 200:
                return {"success": False, "synced": False, "message": f"Servidor respondió con código {res.status_code}"}

            cloud_info = res.json()
            cloud_last_synced = float(cloud_info.get("last_synced") or 0)
            local_last_synced = float(profile_data.get("last_synced") or 0)

            # 2. Descargar de la nube si el servidor es más reciente
            if cloud_last_synced > local_last_synced and cloud_info.get("profile_data"):
                new_profile = cloud_info["profile_data"]
                new_profile["auth_token"] = token
                new_profile["user_id"] = profile_data.get("user_id")
                new_profile["last_synced"] = cloud_last_synced
                PathManager.save_profile_atomic(profile_path, new_profile, trigger_sync=False)
                print(">> [CloudSync] Perfil actualizado desde la nube exitosamente.")
                return {
                    "success": True,
                    "synced": True,
                    "action": "download",
                    "message": "Datos descargados y actualizados desde la nube."
                }

            # 3. Subir a la nube si la copia local es más reciente o la nube está vacía
            else:
                # Actualizar timestamp local y evitar subir el token JWT en texto plano a la BD
                profile_data["last_synced"] = time.time()
                upload_payload = {
                    k: v for k, v in profile_data.items()
                    if k not in ("auth_token", "user_id")
                }
                push_res = requests.post(
                    url_sync,
                    json={"profile_data": upload_payload},
                    headers=headers,
                    timeout=cls.TIMEOUT
                )
                if push_res.status_code == 200:
                    server_last_synced = push_res.json().get("last_synced", profile_data["last_synced"])
                    profile_data["last_synced"] = server_last_synced
                    PathManager.save_profile_atomic(profile_path, profile_data, trigger_sync=False)
                    print(">> [CloudSync] Perfil sincronizado y subido a la nube.")
                    return {
                        "success": True,
                        "synced": True,
                        "action": "upload",
                        "message": "Progreso subido a la nube correctamente."
                    }
                else:
                    return {
                        "success": False,
                        "synced": False,
                        "message": f"Error al subir perfil ({push_res.status_code})"
                    }

        except requests.exceptions.ConnectionError:
            print(f">> [CloudSync] Servidor offline en {cls.SERVER_URL}. Continuando en modo local.")
            return {"success": False, "synced": False, "message": "Servidor offline. Jugando en modo local."}
        except requests.exceptions.Timeout:
            print(">> [CloudSync] Tiempo de espera agotado al sincronizar.")
            return {"success": False, "synced": False, "message": "Tiempo de espera agotado con el servidor."}
        except Exception as e:
            print(f">> [CloudSync] Excepción al sincronizar: {e}")
            return {"success": False, "synced": False, "message": f"Error de sincronización: {e}"}

    # --- HELPER COMÚN PARA ENDPOINTS REST ---
    @classmethod
    def _api_request(cls, method: str, endpoint: str, json_data: dict = None, params: dict = None, auth_required: bool = True) -> dict:
        headers = {}
        if auth_required:
            token = cls.get_auth_token()
            if not token:
                return {"success": False, "error": "Debes iniciar sesión primero."}
            headers["Authorization"] = f"Bearer {token}"

        url = f"{cls.SERVER_URL}{endpoint}"
        try:
            res = requests.request(
                method=method,
                url=url,
                json=json_data,
                params=params,
                headers=headers,
                timeout=cls.TIMEOUT,
            )
            if res.status_code == 401:
                if auth_required:
                    cls.logout()
                return {"success": False, "error": "Sesión expirada. Inicia sesión nuevamente."}
            if res.status_code == 200:
                data = res.json()
                return {"success": True, **data}
            try:
                detail = res.json().get("detail", f"Error {res.status_code}")
            except Exception:
                detail = f"Error {res.status_code} del servidor"
            return {"success": False, "error": detail}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": f"No se pudo conectar con el servidor ({cls.SERVER_URL})."}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Tiempo de espera agotado con el servidor."}
        except Exception as e:
            return {"success": False, "error": f"Error de red: {e}"}

    # --- SISTEMA DE AMIGOS ---
    @classmethod
    def search_users(cls, query: str) -> dict:
        q = (query or "").strip()
        if not q:
            return {"success": False, "error": "Escribe un nombre para buscar."}
        return cls._api_request("GET", "/api/users/search", params={"q": q}, auth_required=True)

    @classmethod
    def send_friend_request(cls, friend_id: int = None, username: str = None) -> dict:
        payload = {}
        if friend_id is not None:
            payload["friend_id"] = int(friend_id)
        if username:
            payload["username"] = username.strip()
        return cls._api_request("POST", "/api/friends/request", json_data=payload, auth_required=True)

    @classmethod
    def respond_friend_request(cls, friendship_id: int, action: str) -> dict:
        return cls._api_request(
            "POST",
            "/api/friends/respond",
            json_data={"friendship_id": int(friendship_id), "action": action},
            auth_required=True,
        )

    @classmethod
    def get_friends(cls) -> dict:
        return cls._api_request("GET", "/api/friends", auth_required=True)

    # --- TEMPORADAS Y COMPETITIVO ---
    @classmethod
    def get_current_season(cls) -> dict:
        return cls._api_request("GET", "/api/season/current", auth_required=True)

    @classmethod
    def get_pending_season_rewards(cls) -> dict:
        return cls._api_request("GET", "/api/season/rewards/pending", auth_required=True)

    @classmethod
    def claim_season_reward(cls, season_id: int) -> dict:
        res = cls._api_request(
            "POST",
            "/api/season/rewards/claim",
            json_data={"season_id": int(season_id)},
            auth_required=True,
        )
        if res.get("success") and isinstance(res.get("reward"), dict):
            rew = res["reward"]
            coins_add = int(rew.get("coins", 0) or 0)
            tickets_add = int(rew.get("tickets", 0) or 0)
            if coins_add > 0 or tickets_add > 0:
                profile_path = PathManager.get_user_profile_path()
                profile = PathManager.load_json(profile_path) or {}
                currencies = profile.setdefault("currencies", {})
                profile["coins"] = int(profile.get("coins", currencies.get("coins", 0)) or 0) + coins_add
                profile["tickets"] = int(profile.get("tickets", currencies.get("tickets", 0)) or 0) + tickets_add
                currencies["coins"] = profile["coins"]
                currencies["tickets"] = profile["tickets"]
                PathManager.save_profile_atomic(profile_path, profile, trigger_sync=False)
        return res

    @classmethod
    def get_leaderboard(cls, limit: int = 50) -> dict:
        return cls._api_request("GET", "/api/leaderboard", params={"limit": limit}, auth_required=False)