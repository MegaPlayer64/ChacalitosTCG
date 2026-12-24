# ARCHITECTURE.md — Chacalitos TCG (LBSB Engine v2)

## 1. Resumen

TCG táctico por turnos 1vs1 (Chacalitos TCG) sobre tablero de 6 columnas × 5 filas (`Board(width=6, height=5)`), con unidades, hechizos y entornos definidos en `src/data/cards.csv` (~203 filas). Cliente Kivy en Python 3 con persistencia offline-first en `user_profile.json` (perfil, inventario, mazos, economía, misiones). Backend separado en FastAPI (`server/`) con matchmaking por WebSocket, amistos/ranked por ELO, sync de perfil y SQLite, desplegado en `https://api.bohrstudy.cl`. Incluye IA heurística local, IA opcional vía Ollama (`gemma2:2b`), y un cargador Google Sheets no usado en producción.

## 2. Árbol de carpetas relevante

```text
├── main.py                      # App Kivy: registra 16 pantallas + sync en background
├── install_deps.bat / .sh       # Instala kivy, requests, PyJWT, fastapi, uvicorn, passlib, psutil
├── package.json                 # Solo metadata npm (no hay JS real)
├── test_*.py                    # 5 scripts de balance/integración con asserts (sin pytest)
├── server/                      # Backend desplegable (independiente del cliente)
│   ├── auth_sync_server.py      # FastAPI REST: /api/register, login, sync, friends, season
│   ├── online_server.py         # WebSocket /ws: colas, salas, relay de acciones, consenso ELO
│   ├── database.py              # SQLite + JWT (users, friendships, seasons, season_stats)
│   └── cloud_sync.py            # Cliente REST del sync offline-first (lo usa el juego)
└── src/
    ├── application/_init_.py    # Vacío (nombre con 1 guion bajo, no es paquete real)
    ├── domain/                  # Motor + reglas + metajuego (ver tabla §4)
    ├── infrastructure/
    │   ├── path_manager.py      # Rutas dev / PyInstaller / Android
    │   ├── cloud_sync.py        # Proxy re-export de server.cloud_sync
    │   └── loaders/             # card_loader (CSV+JSON), card_art_loader, sheets_database
    ├── data/
    │   ├── cards.csv            # Base de datos de cartas
    │   ├── user_profile.json    # Perfil real en modo dev (gitignored)
    │   ├── backupprofile        # Copia antigua de mazo (82 KB)
    │   ├── arcade_map.json, battle_pass_season.json, card_art_config.json,
    │   ├── daily_missions_catalog.json
    │   ├── premade_decks/{arcade,challenges,tag_theme}/   # ~48 mazos JSON (listas de IDs)
    │   ├── test_decks/ y tutorial/
    ├── images/cards/            # Arte de cartas (binarios)
    ├── audio/{music,sound}/     # Audio (binarios)
    └── interfaces/              # 16+ pantallas Kivy
        ├── controllers/         # base, human, ai, llm_ai, online
        └── widgets/             # card_art_widget, dialogue_overlay
```

## 3. Diagrama de dependencias

```mermaid
flowchart LR
    subgraph UI["src/interfaces (Kivy)"]
        MAIN[main.py]
        GAME[game_screen]
        LOBBY[online_lobby_screen]
        META[banner / inventory / shop / result / arcade / missions / calendario]
    end

    subgraph CTRL["interfaces/controllers"]
        AIC[ai_controller]
        LLM[llm_ai_controller]
        ONLC[online_controller]
    end

    subgraph DOM["src/domain (motor)"]
        GS[game_state]
        ABM[ability_manager]
        ENT[unit / board / player / card]
        ECO[gacha / craft / shop / rewards / battle_pass / missions / calendar / tutorial]
    end

    subgraph INFRA["src/infrastructure"]
        PM[path_manager]
        CLD[loaders.card_loader]
        CSPROXY[infrastructure.cloud_sync]
    end

    subgraph SRV["server/ (FastAPI)"]
        AUTH[auth_sync_server REST]
        ROOM[online_server /ws RoomManager]
        DBH[database.py]
    end

    subgraph LOCAL["Estado local"]
        PROF[("user_profile.json")]
        CSV[("cards.csv")]
        DECKS[("premade_decks/*.json")]
        CFG[("arcade_map / bp_season / missions_catalog / tutorial_stages")]
    end

    subgraph EXT["Red / externo"]
        APISRV[("api.bohrstudy.cl REST+WS")]
        SQL[("lbsb_server.db SQLite")]
        OLLAMA[("Ollama :11434")]
        SHEETS[("Google Sheets + credentials.json")]
    end

    MAIN --> GAME & LOBBY & META
    MAIN -. "hilo daemon sync" .-> CSPROXY

    GAME -->|"apply_action / Clock IA"| GS
    GAME -->|"send_action / recv relay"| ONLC
    GAME --> AIC
    AIC --> LLM
    LLM -.HTTP.-> OLLAMA
    LOBBY --> ONLC
    LOBBY --> CSPROXY
    META --> ECO
    ECO --> PM
    ECO --> CLD

    ONLC <-."wss /ws (JWT en query)" .-> APISRV
    CSPROXY -.REST /api/sync.-> APISRV
    AUTH --> DBH
    AUTH --> ROOM
    DBH --> SQL
    ROOM --> SQL

    GS --> ENT
    GS --> ABM
    GS -->|"deck load"| CLD
    ENT --> ABM
    ABM -->|"track misiones"| ECO
    CLD --> CSV
    CLD --> DECKS
    PM --> PROF
    PM --> CFG
    CLD -.solo si se invoca.-> SHEETS
```

## 4. Archivos clave

| Ruta | Responsabilidad | Acoplamientos principales |
|---|---|---|
| `main.py` | Arranca Kivy, registra 16 pantallas, lanza sync en hilo | `src.interfaces.*`, `CloudSyncManager`, `CardLoader` |
| `server/auth_sync_server.py` | REST: registro, login, sync, amigos, temporadas | `database.py`, `online_server.router`, JWT, bcrypt |
| `server/online_server.py` | Matchmaking WS (casual/ranked/salas) y relay de acciones | `database.py`, WebSockets, `room_manager` global |
| `server/database.py` | SQLite: usuarios, amistades, temporadas, ELO; JWT | sqlite3 (`DB_PATH`), PyJWT (`SECRET_KEY`), passlib |
| `server/cloud_sync.py` | Cliente de sync offline-first bidireccional por `last_synced` | `requests`, `PathManager`, `user_profile.json` |
| `src/infrastructure/path_manager.py` | Resuelve rutas dev/PyInstaller/Android; crea perfil default | `os/sys`, Kivy `user_data_dir`, `user_profile.json` |
| `src/infrastructure/loaders/card_loader.py` | Parsea `cards.csv` y mazos JSON a objetos `Unit`/`Card` | `cards.csv`, `Unit`/`Card`, `PathManager`, `copy.deepcopy` |
| `src/infrastructure/loaders/sheets_database.py` | Lee perfiles desde Google Sheets (alternativa legacy) | `gspread`, `credentials.json` (gitignored) |
| `src/domain/game_state.py` | Motor: valida y aplica acciones, turnos, energía, entornos | `Player`, `Board`, `AbilityManager`, `CardLoader`, `MissionManager` |
| `src/domain/ability_manager.py` | Efectos de habilidades por ID de carta (~2.700 líneas) | `Unit`, `GameState`, `AudioManager`, `MissionManager` |
| `src/domain/unit.py` | Entidad unidad; pasivas de daño hardcodeadas por ID | `Card`, `AbilityManager`, `GameState` |
| `src/domain/board.py` | Grilla 6×5 como dict `(x,y) → Unit` | `Unit` |
| `src/domain/player.py` | HP, mano (máx 10), energía, descuentos de costo | `Card` |
| `src/domain/gacha_system.py` | Sobres y banners con pesos; escribe inventario | `cards.csv`, `CardLoader`, perfil, `random` |
| `src/domain/craft_system.py` | Fabricar/reciclar cartas con esencia (tope 4 copias) | perfil, `CardLoader` |
| `src/domain/shop_system.py` | Rotación diaria por fecha-semilla; compra con esencia | `cards.csv`, perfil, `random` global |
| `src/domain/rewards_system.py` | Recompensas post-partida (monedas/esencia/tickets/EXP) | perfil, `BattlePassManager` |
| `src/domain/battle_pass_manager.py` | Pase de batalla mensual con reset por mes | perfil, `battle_pass_season.json` |
| `src/domain/mission_manager.py` | Misiones diarias; el motor trackea daño/curación/kills | perfil, `daily_missions_catalog.json` |
| `src/domain/weekly_calendar_manager.py` | Calendario de login con ciclo de 7 días | perfil (`weekly_calendar`) |
| `src/domain/tutorial_manager.py` | Lecciones/interludio con persistencia idempotente | `tutorial_stages.json`, perfil |
| `src/domain/audio_manager.py` | Singleton de SFX/BGM con carga perezosa | Kivy `SoundLoader`, `PathManager` |
| `src/interfaces/game_screen.py` | Combate: render, aplica acciones, loop IA vía `Clock` | `GameState`, `AI/LLMAIController`, `OnlineController`, `AudioManager` |
| `src/interfaces/controllers/ai_controller.py` | IA heurística por dificultad (EASY/NORMAL/HARD) | `Action/ActionType`, `GameState` |
| `src/interfaces/controllers/llm_ai_controller.py` | IA vía Ollama con fallback heurístico HARD | `AIController`, `requests` a `localhost:11434` |
| `src/interfaces/controllers/online_controller.py` | Cliente WS en hilo propio; callbacks a UI vía `Clock` | `websockets`, servidor `/ws`, Kivy `Clock` |
| `src/interfaces/online_lobby_screen.py` | Lobby ranked/amistoso/amigos/leaderboard | `OnlineController`, `CloudSyncManager` |
| `src/interfaces/deck_builder_screen.py` | Colección y editor de mazos guardados en perfil | `CardLoader`, perfil, `card_styles` |
| `src/interfaces/result_screen.py` | Fin de partida y otorgamiento de recompensas | `RewardsSystem`, `OnlineController` |
| `src/interfaces/arcade_screen.py` | Modo arcade con ruta de etapas generada | `arcade_map.json`, perfil, `random` |
| `src/interfaces/view.py` | Vista de consola legacy (pruebas) | `GameState` |
| `test_balance_and_new_cards.py` (+4) | Scripts de balance/integración con asserts manuales | `CardLoader`, `GameState`, `AbilityManager` |

## 5. Invariantes y riesgos

**Guardado / estado (`user_profile.json`)**
- Todo el perfil es un único JSON reescrito completo mediante patrón leer→mutar→escribir desde **≥9 módulos distintos** (gacha, craft, shop, rewards, missions, battle_pass, weekly_calendar, tutorial, deck_builder, cloud_sync). No hay locking: `main.py` lanza `CloudSyncManager.sync_profile` en un hilo daemon mientras la UI escribe → **race condition real; el último escritor gana** y puede revertir monedas/inventario.
- Doble contabilidad de economía: claves raíz (`coins`, `craft_essence`, `tickets`) y el dict `currencies` se sincronizan manualmente en cada manager; cualquier código nuevo que toque una y no la otra genera desincronización.
- En modo desarrollo `PathManager` escribe el perfil real en `src/data/user_profile.json` (gitignored). Borrar/reponer ese archivo borra progreso local. En binarios (PyInstaller/Android) vive en `%APPDATA%/LBSB_Engine` o `user_data_dir`.
- Formato de mazo: lista plana de IDs int (40 cartas esperadas, tope 4 copias por ID validado en craft/shop). Mazos premade `.json` aceptan lista directa o `{"cards": [...]}`; mazos personales son claves de `perfil["decks"]` (string sin `.json`).

**Red / servidor**
- El servidor **no simula el juego**: `GAME_ACTION`/`END_TURN` se retransmiten tal cual al rival y el mazo lo declara el cliente sin validación. `MATCH_RESULT` es reportado por ambos clientes (consenso 5 s); dos clientes pueden colusionar para fijar el resultado ranked. Reportes contradictorios bloquean el cambio de ELO.
- `SECRET_KEY` de JWT tiene valor default hardcodeado (`"CAMBIA_ESTO_POR_UNA_CLAVE_SECRETA_LARGA_Y_ALEATORIA"`) si no existe la env var; token de 30 días y se envía también en la query del WS (`?token=`), donde puede quedar en logs.
- Sync offline-first por timestamp completo: el push sobrescribe todo el perfil en la nube sin merge por campo; cambiar `last_synced` a mano permite forzar dirección de sync.
- SQLite con conexión nueva por request, sin WAL: endpoints sync de FastAPI (threadpool) pueden chocar con "database is locked" bajo concurrencia.

**Motor / determinismo**
- `GameState.__init__` y `ShopSystem` manipulan el **`random` global del proceso** (`random.seed(seed)` / `random.seed(fecha)`); en online el servidor manda un `seed` compartido, pero cualquier consumo intermedio de `random` (gacha, rewards, 25% de ticket) altera la secuencia de la partida.
- Los efectos de cartas están hardcodeados por **ID numérico** en `unit.py`, `game_state.py` (fusión dual, evolución), `ability_manager.py` y los banners de `gacha_system.py`; reordenar o reciclar IDs de `cards.csv` rompe lógica silenciosamente.
- Reglas de invocación por columnas: Jugador 1 en `X<2`, Jugador 2 en `X>3` (verificado en `human_controller` y en el filtro del LLM). El README dice "5x6" pero el código es `Board(width=6, height=5)`.
- Dependencias no declaradas: `install_deps.*` no instala `websockets` (requerido por `online_controller`) ni `gspread`/`oauth2client` (solo `sheets_database`); no existe `requirements.txt`.
- Fugas de capa: `game_state.py` importa `from kivy import context`; `card_styles.py`, `grid_background.py` y `audio_manager.py` viven en `domain/` pero usan Kivy. `src/application/_init_.py` y `src/domain/_init_.py` usan un solo guion bajo (no son paquetes válidos); los imports mezclan estilos (`from src.domain.x` vs `from domain.x`) porque `main.py` agrega `src/` a `sys.path`.

## 6. No leer por defecto

OpenCode debería omitir estos elementos salvo tarea específica sobre ellos:

- `src/domain/ability_manager.py` (~2.700 líneas de switch por ID): localizar efectos con `grep` por ID de carta, nunca leerlo completo.
- `src/domain/game_state.py` y `src/interfaces/game_screen.py` (>1.300 líneas cada uno): leer por secciones/grep (`apply_action`, `_start_turn`, `_end_turn`, `_tick_ia`).
- `src/data/premade_decks/**` (~48 JSON), `src/data/test_decks/`, `src/data/tutorial/`: solo listas de IDs y config de diálogos; consultar bajo demanda.
- `src/data/cards.csv` (~203 filas): leer el header y filas puntuales, no el archivo completo.
- `src/data/user_profile.json` y `src/data/backupprofile`: datos de usuario local; no versionar ni editar salvo depuración de saves.
- `src/images/**`, `src/audio/music/**`, `src/audio/sound/**`, `.kivy/`: assets binarios.
- `.venv/`, `venv/`, `__pycache__/`, `.git/`, `.agent/`.
- `src/interfaces/dev_art_tool.py`: herramienta interna de encuadre de arte; solo si se toca el pipeline de ilustraciones.
- `package.json`: metadata npm sin código JS real.
