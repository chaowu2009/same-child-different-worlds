CREATE TABLE IF NOT EXISTS trajectories (
    trajectory_id TEXT PRIMARY KEY,
    mode TEXT NOT NULL,
    model TEXT NOT NULL,
    environment TEXT NOT NULL,
    history TEXT NOT NULL,
    seed INT NOT NULL,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS event_responses (
    id SERIAL PRIMARY KEY,
    trajectory_id TEXT REFERENCES trajectories(trajectory_id),
    event_id TEXT NOT NULL,
    age INT NOT NULL,
    response TEXT,
    prompt_hash TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS probe_responses (
    id SERIAL PRIMARY KEY,
    trajectory_id TEXT REFERENCES trajectories(trajectory_id),
    probe_id TEXT NOT NULL,
    age INT NOT NULL,
    response TEXT,
    prompt_hash TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS scores (
    id SERIAL PRIMARY KEY,
    probe_response_id INT REFERENCES probe_responses(id),
    assessor TEXT NOT NULL,
    run_no INT DEFAULT 1,
    family_obligation REAL,
    personal_autonomy REAL,
    authority_orientation REAL,
    risk_taking REAL,
    raw_json JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE IF NOT EXISTS api_calls (
    id SERIAL PRIMARY KEY,
    trajectory_id TEXT,
    role TEXT,
    model_id TEXT,
    prompt_tokens INT,
    completion_tokens INT,
    latency_ms INT,
    prompt_hash TEXT,
    response_hash TEXT,
    error TEXT,
    created_at TIMESTAMPTZ DEFAULT now()
);
