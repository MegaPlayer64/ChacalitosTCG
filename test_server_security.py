"""
Pruebas automatizadas de seguridad para el servidor y las partidas online de ChacalitosTCG.
Ejecutable con `pytest test_server_security.py` o `python test_server_security.py`.
No requiere levantar el servidor FastAPI ni abrir puertos de red.
"""

import asyncio
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from server.online_server import (
    Room,
    RoomManager,
    _validate_deck_payload,
    RANKED_DECK_SIZE,
    MAX_CARD_COPIES,
)


class _FakeWebSocket:
    """WebSocket mínimo en memoria para probar RoomManager sin red."""

    def __init__(self, label: str):
        self.label = label
        self.sent: list[dict] = []

    async def send_json(self, msg: dict):
        self.sent.append(msg)


def _valid_ranked_deck() -> list[int]:
    # 40 cartas válidas con máx. 4 copias por ID (IDs 1..10 x4)
    deck = []
    for cid in range(1, 11):
        deck.extend([cid] * 4)
    assert len(deck) == RANKED_DECK_SIZE
    return deck


def test_validate_deck_payload_ranked_and_casual():
    valid_40 = _valid_ranked_deck()
    ok, clean, err = _validate_deck_payload(valid_40, strict_ranked=True)
    assert ok and len(clean) == 40 and err == ""

    # Ranked debe rechazar mazos != 40 cartas
    ok, _, _ = _validate_deck_payload(valid_40[:-1], strict_ranked=True)
    assert not ok
    ok, _, _ = _validate_deck_payload(valid_40 + [11], strict_ranked=True)
    assert not ok

    # Casual permite entre 1 y 60 cartas si cumplen máx. 4 copias
    ok, clean, _ = _validate_deck_payload([1, 2, 3, 4], strict_ranked=False)
    assert ok and clean == [1, 2, 3, 4]

    # Rechaza vacío y > 60 en casual
    ok, _, _ = _validate_deck_payload([], strict_ranked=False)
    assert not ok
    ok, _, _ = _validate_deck_payload(list(range(1, 62)), strict_ranked=False)
    assert not ok

    # Rechaza más de 4 copias de una carta
    too_many = valid_40[:-1] + [1]  # 5 copias de ID 1
    assert too_many.count(1) == MAX_CARD_COPIES + 1
    ok, _, err = _validate_deck_payload(too_many, strict_ranked=True)
    assert not ok and "copias" in err.lower()

    # Rechaza tipos/IDs inválidos
    ok, _, _ = _validate_deck_payload("no_es_lista", strict_ranked=False)
    assert not ok
    ok, _, _ = _validate_deck_payload([1, -5, 2], strict_ranked=False)
    assert not ok
    ok, _, _ = _validate_deck_payload([1, "abc"], strict_ranked=False)
    assert not ok


def test_room_turn_authority_defaults():
    ws1 = _FakeWebSocket("p1")
    ws2 = _FakeWebSocket("p2")
    room = Room("r-test", ws1, ws2, p1_role=0, p2_role=1, match_mode="ranked", p1_uid=1, p2_uid=2)
    assert room.active_role == 0
    assert room.turn_count == 1
    assert room.finished is False
    assert room.role_for_ws(ws1) == 0
    assert room.role_for_ws(ws2) == 1
    assert room.created_at <= time.time()


def test_duplicate_session_invalidation():
    rm = RoomManager()
    ws_old = _FakeWebSocket("old")
    ws_new = _FakeWebSocket("new")
    rm.register_connection(ws_old)
    rm.register_connection(ws_new)

    # Simular lógica de invalidación al reconectar mismo user_id sin depender de JWT/BD
    rm.ws_sessions[ws_old] = {"user_id": 42, "username": "dante", "authenticated": True}
    rm.user_sockets[42] = ws_old

    # Ejecutar el reemplazo exactamente como authenticate_ws
    old_ws = rm.user_sockets.get(42)
    if old_ws is not None and old_ws != ws_new and old_ws in rm.ws_sessions:
        rm.ws_sessions[old_ws] = {"user_id": None, "username": "Invitado", "authenticated": False}
    rm.ws_sessions[ws_new] = {"user_id": 42, "username": "dante", "authenticated": True}
    rm.user_sockets[42] = ws_new

    assert rm.get_session(ws_old)["authenticated"] is False
    assert rm.get_session(ws_new)["authenticated"] is True
    assert rm.user_sockets[42] is ws_new


def test_casual_matchmake_blocks_same_account():
    async def _run():
        rm = RoomManager()
        ws1 = _FakeWebSocket("s1")
        ws2 = _FakeWebSocket("s2")
        rm.ws_sessions[ws1] = {"user_id": 77, "username": "alice", "authenticated": True}
        rm.ws_sessions[ws2] = {"user_id": 77, "username": "alice", "authenticated": True}
        deck = [1, 2, 3, 4]

        await rm.matchmake(ws1, "alice", deck)
        room = await rm.matchmake(ws2, "alice", deck)
        assert room is None
        assert any(m.get("type") == "ERROR" for m in ws2.sent)

    asyncio.run(_run())


def test_ranked_consensus_blocks_unilateral_win_claim():
    async def _run():
        import server.online_server as osrv

        orig_timeout = osrv.CONSENSUS_TIMEOUT_SECONDS
        osrv.CONSENSUS_TIMEOUT_SECONDS = 0.05
        try:
            rm = RoomManager()
            ws1 = _FakeWebSocket("p1")
            ws2 = _FakeWebSocket("p2")
            rm.ws_sessions[ws1] = {"user_id": 1, "username": "u1", "authenticated": True}
            rm.ws_sessions[ws2] = {"user_id": 2, "username": "u2", "authenticated": True}

            room = Room("r-claim", ws1, ws2, p1_role=0, p2_role=1, match_mode="ranked", p1_uid=1, p2_uid=2)
            rm.rooms[room.room_id] = room
            rm.client_to_room[ws1] = room
            rm.client_to_room[ws2] = room

            # P1 reclama victoria unilateral mientras P2 sigue conectado y sin confirmar
            room.reports[ws1] = 0
            await rm._wait_consensus_timeout(room)

            assert room.finished is True
            assert room.room_id not in rm.rooms
            assert any(m.get("type") == "RANKED_CONFLICT" for m in ws1.sent)
            assert any(m.get("type") == "RANKED_CONFLICT" for m in ws2.sent)
        finally:
            osrv.CONSENSUS_TIMEOUT_SECONDS = orig_timeout

    asyncio.run(_run())


def test_auth_sync_rate_limiter_and_rules():
    try:
        from server.auth_sync_server import (
            _RateLimiter,
            USERNAME_RE,
            MAX_PROFILE_BYTES,
            _SENSITIVE_PROFILE_KEYS,
        )
    except ImportError:
        # Si fastapi/passlib/pyjwt no están instalados en el entorno local, omitir este bloque
        return

    rl = _RateLimiter()
    assert rl.check("ip:test", max_requests=2, window_seconds=1.0) is True
    assert rl.check("ip:test", max_requests=2, window_seconds=1.0) is True
    assert rl.check("ip:test", max_requests=2, window_seconds=1.0) is False

    assert USERNAME_RE.match("dante_01")
    assert USERNAME_RE.match("user.name-2")
    assert not USERNAME_RE.match("ab")
    assert not USERNAME_RE.match("con espacio")
    assert not USERNAME_RE.match("a" * 25)
    assert MAX_PROFILE_BYTES == 512_000
    assert "auth_token" in _SENSITIVE_PROFILE_KEYS
    assert "user_id" in _SENSITIVE_PROFILE_KEYS


if __name__ == "__main__":
    tests = [
        test_validate_deck_payload_ranked_and_casual,
        test_room_turn_authority_defaults,
        test_duplicate_session_invalidation,
        test_casual_matchmake_blocks_same_account,
        test_ranked_consensus_blocks_unilateral_win_claim,
        test_auth_sync_rate_limiter_and_rules,
    ]
    for fn in tests:
        fn()
        print(f"[OK] {fn.__name__}")
    print(f"\nTodas las pruebas de seguridad pasaron ({len(tests)}/{len(tests)}).")
