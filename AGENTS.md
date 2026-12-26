# AGENTS.md — Reglas de trabajo para ChacalitosTCG

## 1. Contexto rápido y convenciones
- **Proyecto:** TCG táctico en Python/Kivy con backend FastAPI en `server/` (`api.bohrstudy.cl`).
- **Tablero:** `Board(width=6, height=5)` → `x ∈ [0..5]` (6 columnas, largo entre bases laterales) e `y ∈ [0..4]` (5 filas/carriles de alto). En el README puede aparecer como `5×6` (apaisado: filas × columnas). **No inviertas `width`/`height` ni `x`/`y`.**
- **Regla de contexto (ahorro de tokens):** NO leas completo `src/domain/ability_manager.py` (~2.700 líneas). Usa `grep`/búsqueda puntual por ID de carta o nombre del método.
- **Fuente de verdad de cartas:** `src/data/cards.csv` (IDs 1–183). Respeta mayúsculas/minúsculas usando siempre `.strip().lower()` al comparar etiquetas (`jackpots`, `mish-og`, `mish-neo`, `ex-estudiantes`, `sucesores`, `tecnológico`).

## 2. Prioridad actual — Paso 1 (Estabilidad de datos y limpieza base)
Ejecuta estos cambios en orden, haciendo verificaciones mínimas tras cada bloque:

- [ ] **1.1 Escritura atómica + Lock en `user_profile.json`:**
  - Crear un helper único (ej. `save_profile_atomic(path, data)` con `threading.RLock()` + escribir a `.tmp` + `os.replace`).
  - Reemplazar las reescrituras directas en los managers y en el hilo daemon de sync de `main.py` para evitar *race conditions* o archivos truncados.
- [ ] **1.2 Aislar RNG (`random.Random`):**
  - Evitar que `GameState` y `ShopSystem` siembren el `random` global del proceso.
  - Usar instancias locales (`self.rng = random.Random(seed)`) para no contaminar tiradas de gacha ni recompensas.
- [ ] **1.3 Normalización de etiquetas residuales:**
  - En `src/domain/gacha_system.py` (y cualquier referencia pendiente), reemplazar `"Fuerzas Especiales Valenzuela"` → `"Jackpots"` y asegurar comparaciones en minúsculas (`.lower()`) para `mish-og` / `mish-neo`.
- [ ] **1.4 Dependencias declaradas:**
  - Revisar `install_deps.*` / `requirements*.txt` y añadir si faltan: `websockets`, `gspread`, `oauth2client`.

## 3. Backlog (NO tocar en este PR/paso)
- [ ] **Paso 2 — Servidor con autoridad:** validar mazos y resultados en `server/` antes de registrar ranked (no depender solo del consenso de 2 clientes).
- [ ] **Paso 3 — Auth en producción:** mover `SECRET_KEY` JWT fuera de `server/database.py` a variable de entorno y evitar enviar el token en la query string del WebSocket.
- [ ] **Paso 4 — Desacoplar efectos por ID:** migrar gradualmente condicionales hardcodeados (`unit.py`, `game_state.py`, `gacha_system.py`) a metadatos/claves de `cards.csv`.

## 4. Verificación obligatoria antes de terminar
1. Validar sintaxis con `ast.parse` o `py_compile` sobre los archivos modificados.
2. Confirmar que el proyecto sigue cargando el perfil offline y el tablero `6×5` sin errores.
3. No romper asserts existentes en `test_balance_and_new_cards.py` (salvo los que ya estén desactualizados frente al CSV).