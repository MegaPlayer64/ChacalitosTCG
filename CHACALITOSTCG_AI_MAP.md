# Mapa de Arquitectura y Guía para IAs — ChacalitosTCG (`LBSB Engine v2`)

> **Propósito de este documento:** Servir como contexto maestro y autocontenido para que cualquier IA (LLM, asistente de código o agente de diseño) comprenda rápidamente **de qué trata ChacalitosTCG, cuáles son sus reglas de juego, cómo está organizado el código, cómo fluyen los datos y qué invariantes no debe romper**.
>
> **Nota de vigencia:** Este mapa complementa `ARCHITECTURE.md` y `AGENTS.md` con una vista unificada de **juego + arquitectura técnica**, verificada directamente contra el repositorio actual.

---

## 1. ¿Qué es ChacalitosTCG?

**ChacalitosTCG** es un **juego de cartas coleccionables (TCG) táctico por turnos 1vs1**, inspirado en:
- **Posicionamiento en cuadrícula táctica** (estilo *Fire Emblem* / *Advance Wars*).
- **Gestión de recursos y sinergias por cartas/entornos** (estilo *PvZ Heroes*).
- **Temática escolar chilena:** representa de forma abstracta personajes, eventos y dinámicas grupales ("Tags" o facciones como `Jackpots`, `Cabezal de Tren`, `3_NAI`, `Derma-patch`, `Tralaleros`, `Mish-OG`, `Mish-Neo`, `Ex-estudiantes`, `Sucesores`, `Deportistas`, `Futboleros`, `Artista`, `Músico`, `Danza`, `Literatura`, `Tecnológico`, `PlaceHolder`, `Nuevo`).

### Stack tecnológico
- **Cliente:** Python 3 + **Kivy** (multiplataforma: Windows, Linux, macOS, Android, iOS).
- **Persistencia local (offline-first):** CSV (`cards.csv`) y JSON (`user_profile.json` y catálogos).
- **Backend online:** **FastAPI** (`server/`) con **SQLite** + **JWT** + **WebSockets** (`/ws`), desplegado en `https://api.bohrstudy.cl`.
- **IA en juego:** Heurística local (`EASY` / `NORMAL` / `HARD`) + IA opcional vía **Ollama** (`localhost:11434`, con fallback heurístico `HARD`).

---

## 2. Reglas Fundamentales del Juego

| Elemento | Regla en código | Fuente de verdad |
| :--- | :--- | :--- |
| **Tablero** | Matriz de **6 columnas × 5 filas**: `Board(width=6, height=5)` → `x ∈ [0..5]`, `y ∈ [0..4]`. *(El README dice "5×6" en formato filas×columnas; nunca invertir `width`/`height` ni `x`/`y` en código).* | `src/domain/board.py` |
| **Zonas de invocación** | Jugador 1 (`id=0`): `x < 2`. Jugador 2 (`id=1`): `x > 3`. Centro (`x ∈ {2, 3}`): zona neutral de combate. | `human_controller.py`, `llm_ai_controller.py` |
| **Salud (HP) y objetivo** | Cada jugador inicia con **80 HP**. Gana quien reduzca la vida del oponente a 0. | `src/domain/player.py` |
| **Mazo y mano** | Mazos de **40 cartas** (máximo 4 copias por ID en craft/shop). Mano máxima de **10 cartas**. | `player.py`, `craft_system.py` |
| **Energía** | Progresiva: en cada turno aumenta `max_energy += 1` y recarga `current_energy = max_energy + bonus_energy_next_turn`. Existen pasivas de descuento (`calcular_costo_efectivo`). | `src/domain/player.py` |
| **Tipos de carta** | 1) `unit`: unidades en el tablero con Vida, Ataque, Velocidad y Rango.<br>2) `spell` (trucos): efectos instantáneos.<br>3) `building` (entornos): reglas globales que afectan a ambos jugadores. | `src/data/cards.csv`, `card.py`, `environment.py` |
| **Rarezas** | `Común`, `Especial`, `Épica`, `Excelencia`, `Ficha`. | `src/data/cards.csv` |
| **Acciones (`ActionType`)** | `PLAY_UNIT`, `PLAY_TRICK`, `PLAY_ENVIRONMENT`, `PLAY_CARD`, `PLAY_SPELL`, `ACTIVATE_ABILITY`, `MOVE`, `ATTACK`, `ATTACK_BASE`, `END_TURN`, `RESOLVE_ABILITY`, `CANCEL_ABILITY`. | `src/domain/action_type.py`, `action.py` |
| **Mecánicas avanzadas** | Fusiones duales (requieren controlar dos unidades específicas), Evoluciones, Escudos (reducción 50% al primer golpe), Estados (`Mojado`, inmovilización), Zonas (`Zona Foco`), Clones y Fichas (`Cuerpo Falso`). | `ability_manager.py`, `game_state.py`, `unit.py` |

### Esquema de la base de datos de cartas (`src/data/cards.csv`)
Contiene cartas con **IDs `1` a `183`** (217 líneas de archivo por descripciones multilínea).
Columnas exactas:
```text
ID, Nombre, CardType, Rareza, Coste, Vida, Ataque, Velocidad, Rango_ataque, Grupos, Descripción habilidad especial, Temática
```

---

## 3. Mapa de Arquitectura por Capas

```mermaid
flowchart TB
    subgraph CLIENT["Cliente Kivy (main.py — 17 pantallas)"]
        UI["src/interfaces/*\nMenu, Lobby, DeckBuilder, Banner,\nShop, Arcade, Tutorial, Misiones,\nBattlePass, Calendario, Result, Login"]
        GSCREEN["src/interfaces/game_screen.py\nCombate + render + Clock"]
        CTRL["src/interfaces/controllers/\nhuman | ai | llm_ai | online"]
    end

    subgraph DOMAIN["src/domain/ — Motor y Metajuego"]
        CORE["Núcleo de combate\ngame_state | ability_manager\nunit | board | player | card | environment\naction | action_type"]
        META["Metajuego y economía\ngacha_system | craft_system | shop_system\nrewards_system | battle_pass_manager\nmission_manager | weekly_calendar_manager\ntutorial_manager | deck_system"]
        KIVY_LEAK["Utilidades con dependencia Kivy\naudio_manager | card_styles | grid_background"]
    end

    subgraph INFRA["src/infrastructure/"]
        PM["path_manager.py\nRutas dev/PyInstaller/Android\n+ save_profile_atomic"]
        LOAD["loaders/\ncard_loader | card_art_loader | sheets_database"]
        CSPROXY["cloud_sync.py (proxy)"]
    end

    subgraph DATA["src/data/ (Estado local)"]
        CSV[("cards.csv\n(IDs 1–183)")]
        PROF[("user_profile.json\n(offline-first)")]
        DECKS[("premade_decks/\n43 mazos JSON")]
        CFG[("arcade_map | battle_pass_season\ndaily_missions_catalog | tutorial/\ncard_art_config")]
    end

    subgraph SERVER["server/ (FastAPI — api.bohrstudy.cl)"]
        REST["auth_sync_server.py\nREST /api/*"]
        WS["online_server.py\nWebSocket /ws (RoomManager)"]
        DB["database.py\nSQLite + JWT + bcrypt"]
        CSYNC["cloud_sync.py\nSync por last_synced"]
    end

    UI --> META
    UI --> GSCREEN
    GSCREEN --> CTRL
    GSCREEN --> CORE
    CTRL --> CORE
    CTRL -. "HTTP localhost:11434" .-> OLLAMA[("Ollama LLM\n(opcional)")]
    CTRL <-. "wss /ws" .-> WS
    META --> PM
    META --> LOAD
    CORE --> LOAD
    CORE --> META
    LOAD --> CSV & DECKS
    PM --> PROF & CFG
    UI -. "hilo daemon sync" .-> CSPROXY
    CSPROXY --> CSYNC
    CSYNC -. "REST /api/sync" .-> REST
    REST --> DB
    WS --> DB
```

---

## 4. Estructura del Repositorio

```text
LBSB Engine v2/
├── main.py                           # Punto de entrada Kivy; carga cartas, registra 17 pantallas, sync en background
├── AGENTS.md                         # Reglas de trabajo y backlog para agentes
├── ARCHITECTURE.md                   # Resumen técnico conciso (orientado a OpenCode)
├── CHACALITOSTCG_AI_MAP.md           # Este mapa completo (juego + arquitectura para IAs)
├── README.md                         # Presentación pública del proyecto
├── install_deps.bat / .sh            # Instaladores de dependencias
├── test_balance_and_new_cards.py     # Script de balance/integración (asserts manuales, sin pytest)
├── test_cards_136_149.py
├── test_cards_176_180_and_updates.py
├── test_cards_batch.py
├── test_time_progression.py
├── server/
│   ├── auth_sync_server.py           # API REST FastAPI (auth, sync, amigos, temporadas, leaderboard)
│   ├── online_server.py              # WebSocket /ws (matchmaking, salas, retos, relay, consenso ELO)
│   ├── database.py                   # SQLite (users, friendships, seasons, season_stats) + JWT
│   └── cloud_sync.py                 # Cliente REST bidireccional usado por main.py y lobby
└── src/
    ├── application/_init_.py         # Vacío (1 guion bajo, no es paquete real)
    ├── domain/                       # Motor de reglas, entidades, metajuego (ver §5)
    ├── infrastructure/
    │   ├── path_manager.py           # Resolución de rutas + guardado atómico
    │   ├── cloud_sync.py             # Re-export de server.cloud_sync
    │   └── loaders/                  # card_loader.py, card_art_loader.py, sheets_database.py
    ├── interfaces/
    │   ├── 17 pantallas registradas en main.py (+ dialogue_screen.py, dev_art_tool.py, view.py)
    │   ├── controllers/              # base, human, ai, llm_ai, online
    │   └── widgets/                  # card_art_widget, dialogue_overlay
    ├── data/
    │   ├── cards.csv                 # Fuente de verdad de cartas (IDs 1–183)
    │   ├── user_profile.json         # Perfil local real (gitignored en dev)
    │   ├── arcade_map.json, battle_pass_season.json, card_art_config.json, daily_missions_catalog.json
    │   ├── premade_decks/            # 43 mazos JSON: arcade (35), challenges (1), tag_theme (7)
    │   ├── test_decks/ y tutorial/
    ├── images/                       # Arte de cartas y UI (binarios)
    └── audio/                        # Música y efectos de sonido (binarios)
```

---

## 5. Flujo de Pantallas (`main.py` — 17 pantallas en `ScreenManager`)

1. `menu_screen` (`MenuPrincipal`) — Pantalla inicial.
2. `selection_screen` (`PantallaSeleccion`) — Selección de mazo/modo.
3. `online_lobby_screen` (`OnlineLobbyScreen`) — Matchmaking ranked/casual, salas, amigos, leaderboard.
4. `vs_screen` (`PantallaVersus`) — Transición previa al combate.
5. `game_screen` (`PantallaJuego`) — Combate principal sobre el tablero `6×5`.
6. `result_screen` (`PantallaResultado`) — Resultado y entrega de recompensas.
7. `inventory_screen` (`PantallaInventario`) — Colección de cartas.
8. `banner_screen` (`PantallaBanner`) — Gacha / apertura de sobres.
9. `deck_builder_screen` (`PantallaDeckBuilder`) — Editor de mazos (guarda vía `DeckSystem`).
10. `shop_screen` (`PantallaTienda`) — Tienda diaria por esencia.
11. `options_screen` (`PantallaOpciones`) — Configuración.
12. `arcade_screen` (`PantallaArcade`) — Modo arcade con ruta de etapas (`arcade_map.json`).
13. `tutorial_screen` (`PantallaTutorial`) — Tutorial guiado.
14. `missions_screen` (`PantallaMisiones`) — Misiones diarias.
15. `battle_pass` (`BattlePassView`) — Pase de batalla mensual.
16. `login_screen` (`LoginScreen`) — Inicio de sesión / registro.
17. `calendar_screen` (`PantallaCalendario`) — Calendario de login (ciclo de 7 días).

---

## 6. Backend y Protocolo de Red (`server/`)

### API REST (`server/auth_sync_server.py`)
| Método | Ruta | Función |
| :--- | :--- | :--- |
| `POST` | `/api/register` | Registro de usuario + bcrypt + inicializa `season_stats` + JWT |
| `POST` | `/api/login` | Autenticación + JWT |
| `GET` | `/api/sync` | Descarga `profile_data` y `last_synced` |
| `POST` | `/api/sync` | Sube `profile_data` completo y actualiza `last_synced` |
| `GET` | `/api/users/search` | Búsqueda de usuarios por query `q` |
| `POST` | `/api/friends/request` | Enviar solicitud de amistad |
| `POST` | `/api/friends/respond` | Aceptar/rechazar solicitud |
| `GET` | `/api/friends` | Lista de amigos con estado online en tiempo real (`room_manager`) |
| `GET` | `/api/season/current` | Temporada activa + stats del jugador |
| `GET` | `/api/leaderboard` | Ranking ELO (límite 1–100, default 50) |

### WebSocket `/ws` (`server/online_server.py`)
El servidor **actúa como relay de acciones** (no simula la partida en el servidor) y coordina:
- **Autenticación:** `AUTH_OK`, `AUTH_ERROR`.
- **Matchmaking y salas:** `MATCH_FOUND`, `ROOM_CREATED`, `RANKED_QUEUE_STATUS`, `WAIT_CANCELLED`.
- **Desafíos entre amigos:** `CHALLENGE_SENT`, `CHALLENGE_RECEIVED`, `CHALLENGE_DECLINED`.
- **Gameplay en tiempo real:** `START_TURN`, `OPPONENT_ACTION`, `OPPONENT_DISCONNECTED`.
- **Consenso de ELO:** `RANKED_UPDATED`, `RANKED_CONFLICT` (requiere reporte coincidente de ambos clientes).
- **Errores:** `ERROR`.

---

## 7. Convenciones, Riesgos e Instrucciones para Otras IAs

### Dónde mirar según la tarea
- **Nueva carta o cambio de balance:** `src/data/cards.csv` → buscar por ID en `src/domain/ability_manager.py` (con `grep`, **no leer el archivo entero** de ~145 KB) → revisar `unit.py` / `game_state.py` si es fusión, evolución o pasiva especial → validar con `test_balance_and_new_cards.py` u otros `test_*.py`.
- **Economía / gacha / tienda / misiones:** `src/domain/{gacha_system,craft_system,shop_system,rewards_system,battle_pass_manager,mission_manager,weekly_calendar_manager}.py`.
- **Persistencia de mazos y perfil:** `src/domain/deck_system.py` ya utiliza `PathManager.save_profile_atomic(ruta_perfil, perfil)`. Verificar antes de asumir que un módulo no es atómico.
- **Multijugador / auth / ELO:** `server/{auth_sync_server,online_server,database,cloud_sync}.py` y `src/interfaces/controllers/online_controller.py`.
- **IA del juego:** `src/interfaces/controllers/ai_controller.py` y `llm_ai_controller.py`.

### Invariantes críticos (NO romper)
1. **Orientación del tablero:** Siempre `Board(width=6, height=5)` (`x ∈ [0..5]`, `y ∈ [0..4]`).
2. **IDs de cartas inmutables:** Mucha lógica en `ability_manager.py`, `unit.py`, `game_state.py` y `environment.py` (ej. Sala STEAM = ID `55`) depende del ID numérico exacto. No reciclar ni reordenar IDs en `cards.csv`.
3. **Normalización de etiquetas (`Grupos`):** Comparar siempre usando `.strip().lower()`.
4. **Doble contabilidad en `user_profile.json`:** Vigilar que claves raíz (`coins`, `craft_essence`, `tickets`) y `currencies` no queden desincronizadas al modificar economía.
5. **Autoridad del servidor (riesgo conocido):** El online depende de relay entre clientes y consenso bilateral de resultados; `SECRET_KEY` JWT debe venir de variable de entorno en producción.
6. **Archivos que no conviene leer completos por tamaño/utilidad:**
   - `src/domain/ability_manager.py` (~145 KB) → usar `grep` por ID.
   - `src/domain/game_state.py` (~78 KB) y `src/interfaces/game_screen.py` (~75 KB) → leer por secciones.
   - `src/data/cards.csv` (~41 KB) → leer encabezado y filas puntuales.
   - `src/data/user_profile.json`, `backupprofile`, `src/images/**`, `src/audio/**`, `.venv/`, `venv/`, `.git/`.
