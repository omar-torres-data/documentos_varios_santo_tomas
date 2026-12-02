-- Esquema de la base de datos de TutorPro (SQLite en el preproyecto; PostgreSQL en Django).
-- Los estudiantes se identifican con un SEUDÓNIMO en las tablas de analítica (Ley 1581 de 2012).

-- ------------------------------------------------------------- telemetría y analítica
-- Cada llamada al modelo de lenguaje (telemetria/proveedor_medido.py)
CREATE TABLE IF NOT EXISTS eventos_llm (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    sesion_id TEXT,
    estudiante TEXT,              -- seudónimo
    agente TEXT,                  -- docente | copiloto | ejercicios
    tarea TEXT,
    proveedor TEXT,
    modelo TEXT,
    version_prompt TEXT,
    tokens_entrada INTEGER,
    tokens_salida INTEGER,
    latencia_ms INTEGER,
    costo_usd REAL,
    ok INTEGER,
    error TEXT
);
CREATE INDEX IF NOT EXISTS ix_eventos_estudiante ON eventos_llm (estudiante, ts);
CREATE INDEX IF NOT EXISTS ix_eventos_agente ON eventos_llm (agente, ts);

-- Cada ayuda del copiloto (resultado pedagógico de la interacción)
CREATE TABLE IF NOT EXISTS interacciones_copiloto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    estudiante TEXT,              -- seudónimo
    ejercicio_id TEXT,
    tema TEXT,
    lenguaje TEXT,
    disparador TEXT,
    intentos INTEGER,
    nivel_pista INTEGER,
    estado TEXT,
    derivar_docente INTEGER,
    tema_docente TEXT,
    json_valido INTEGER,
    fuga_bloqueada INTEGER,
    tokens_entrada INTEGER,
    tokens_salida INTEGER,
    latencia_ms INTEGER
);
CREATE INDEX IF NOT EXISTS ix_interacciones_ejercicio ON interacciones_copiloto (ejercicio_id);
CREATE INDEX IF NOT EXISTS ix_interacciones_estudiante ON interacciones_copiloto (estudiante, ts);

-- ------------------------------------------------------------- usuarios (Fase 3: estructura)
CREATE TABLE IF NOT EXISTS usuarios (
    id TEXT PRIMARY KEY,                     -- UUID
    correo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    hash_contrasena TEXT NOT NULL,
    seudonimo TEXT UNIQUE NOT NULL,          -- identificador para analítica e investigación
    experiencia TEXT,
    creado_en TEXT NOT NULL,
    consentimiento_version TEXT,
    consentimiento_fecha TEXT,
    activo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS suscripciones (
    id TEXT PRIMARY KEY,
    usuario_id TEXT NOT NULL REFERENCES usuarios (id),
    plan TEXT NOT NULL,                      -- gratuito | mensual | curso…
    inicio TEXT NOT NULL,
    fin TEXT,                                -- NULL = sin vencimiento
    estado TEXT NOT NULL DEFAULT 'activa'    -- activa | cancelada | suspendida
);
CREATE INDEX IF NOT EXISTS ix_suscripciones_usuario ON suscripciones (usuario_id);

-- ------------------------------------------------------------- trayectoria (Fase 3: estructura)
CREATE TABLE IF NOT EXISTS sesiones (
    id TEXT PRIMARY KEY,
    estudiante TEXT NOT NULL,                -- seudónimo
    inicio TEXT NOT NULL,
    fin TEXT
);

CREATE TABLE IF NOT EXISTS progreso_tema (
    estudiante TEXT NOT NULL,                -- seudónimo
    tema TEXT NOT NULL,
    visto INTEGER NOT NULL DEFAULT 0,
    ejercicios_intentados INTEGER NOT NULL DEFAULT 0,
    ejercicios_resueltos INTEGER NOT NULL DEFAULT 0,
    actualizado TEXT NOT NULL,
    PRIMARY KEY (estudiante, tema)
);
