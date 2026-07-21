"""
=============================================================================
SCDW v6 — "Same Agent, Different Contexts"
Single-file experiment runner: smoke test -> variance pilot -> confirmatory
Windows + local PostgreSQL + OpenAI-compatible APIs
=============================================================================

USAGE (from a terminal / PowerShell):

    python run_scdw.py --setup-db                # create tables (run once)
    python run_scdw.py --mode smoke              # Week 1: 1 trajectory/cell (12 total)
    python run_scdw.py --mode pilot              # Weeks 3-4: 3/cell (36 total)
    python run_scdw.py --mode confirm            # Week 5: N/cell from CONFIG
    python run_scdw.py --score                   # run blind dual-assessor scoring
    python run_scdw.py --export                  # export scores + quick analysis

Requires a .env file next to this script:

    OPENAI_API_KEY=sk-...
    DEEPSEEK_API_KEY=sk-...
    PGHOST=localhost
    PGPORT=5432
    PGDATABASE=scdw
    PGUSER=postgres
    PGPASSWORD=yourpassword
=============================================================================
"""

import os
import sys
import json
import time
import random
import hashlib
import argparse
import itertools
from datetime import datetime, timezone
from content import PERSONA, EVENTS, PROBES, RUBRIC

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor, Json
except ImportError:
    sys.exit("Missing psycopg2. Run:  pip install psycopg2-binary")

try:
    from openai import OpenAI
except ImportError:
    sys.exit("Missing openai. Run:  pip install openai")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # .env optional if env vars are set another way

# =============================================================================
# CONFIG — edit model IDs here if your account uses different ones
# =============================================================================

CONFIG = {
    "models": {
        "gpt": {
            "model_id": "gpt-5.6-terra",          # per v6 spec; swap if unavailable
            "base_url": None,                      # default OpenAI endpoint
            "key_env": "OPENAI_API_KEY",
            "actor_kwargs": {"reasoning_effort": "none"},   # non-thinking mode
            "assessor_kwargs": {"reasoning_effort": "none"},
        },
        "deepseek": {
            "model_id": "deepseek-v4-flash",       # per v6 spec; swap if unavailable
            "base_url": "https://api.deepseek.com",
            "key_env": "DEEPSEEK_API_KEY",
            "actor_kwargs": {"extra_body": {"thinking": {"type": "disabled"}}},
            "assessor_kwargs": {"extra_body": {"thinking": {"type": "disabled"}}},
        },
    },
    "actor_temperature": 1.0,      # frozen after smoke test per v6
    "assessor_temperature": 0.0,   # deterministic scoring per v6
    "max_output_tokens": 600,
    "retries": 8,
    "retry_wait_s": 10,
    "n_per_cell": {"smoke": 1, "pilot": 3, "confirm": 25},
    "max_calls_guard": 30000,      # hard stop safety
}

ENVIRONMENTS = ["F", "A"]          # family-obligation vs autonomy-oriented
HISTORY = ["M0", "M1", "M2"]       # no history / sham history / full history
MODELS = ["gpt", "deepseek"]
DIMENSIONS = ["family_obligation", "personal_autonomy",
              "authority_orientation", "risk_taking"]

# =============================================================================
# EXPERIMENTAL CONTENT (smoke-test skeleton: 10 events, baseline + 3 probes)
# For the full run, extend EVENTS to the frozen 30-event skeleton and
# PROBES to the 11-checkpoint battery, keeping this same structure.
# =============================================================================



# Probe checkpoints (identical across all cells; never stored in memory)


# Deterministic retrieval manifest: last 4 events + first event as anchor
def retrieval_slots(event_index):
    """Return list of event indices eligible for memory packets (max 5 here;
    full design uses 8 slots: 4 recent + 2 dimension anchors + 2 long-term)."""
    if event_index == 0:
        return []
    recent = list(range(max(0, event_index - 4), event_index))
    anchors = [0] if 0 not in recent else []
    return anchors + recent

# =============================================================================
# DATABASE
# =============================================================================

def db_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "scdw"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )

SCHEMA = """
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
"""

def setup_db():
    with db_conn() as conn, conn.cursor() as cur:
        cur.execute(SCHEMA)
    print("Database tables created (or already exist).")

# =============================================================================
# API CLIENT
# =============================================================================

_clients = {}

def client_for(model_key):
    if model_key not in _clients:
        cfg = CONFIG["models"][model_key]
        key = os.getenv(cfg["key_env"])
        if not key:
            sys.exit(f"Missing env var {cfg['key_env']} (put it in .env)")
        _clients[model_key] = OpenAI(api_key=key, base_url=cfg["base_url"])
    return _clients[model_key]

# Per-model capability cache so we only learn quirks once
_model_quirks = {}

def call_llm(model_key, system, user, temperature, role, trajectory_id=None,
             extra=None):
    cfg = CONFIG["models"][model_key]
    kwargs = dict(cfg.get(f"{role}_kwargs") or {})
    if extra:
        kwargs.update(extra)
    prompt_hash = hashlib.sha256((system + user).encode()).hexdigest()[:16]

    # Apply previously-learned quirks for this model
    q = _model_quirks.get(cfg["model_id"], {})
    token_param = q.get("token_param", "max_tokens")
    if q.get("force_temp1"):
        temperature = 1

    last_err = None
    attempt = 0
    while attempt < CONFIG["retries"]:
        t0 = time.time()
        try:
            resp = client_for(model_key).chat.completions.create(
                model=cfg["model_id"],
                messages=[{"role": "system", "content": system},
                          {"role": "user", "content": user}],
                temperature=temperature,
                **{token_param: CONFIG["max_output_tokens"]},
                **kwargs,
            )
            text = (resp.choices[0].message.content or "").strip()
            if not text:
                last_err = "empty completion"
                attempt += 1
                time.sleep(CONFIG["retry_wait_s"])
                continue
            usage = getattr(resp, "usage", None)
            with db_conn() as conn, conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO api_calls (trajectory_id, role, model_id,
                       prompt_tokens, completion_tokens, latency_ms,
                       prompt_hash, response_hash)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (trajectory_id, role, cfg["model_id"],
                     getattr(usage, "prompt_tokens", None),
                     getattr(usage, "completion_tokens", None),
                     int((time.time() - t0) * 1000), prompt_hash,
                     hashlib.sha256(text.encode()).hexdigest()[:16]))
            return text, prompt_hash
        except Exception as e:
            msg = str(e)
            fixed = False
            if "max_completion_tokens" in msg and token_param == "max_tokens":
                token_param = "max_completion_tokens"
                _model_quirks.setdefault(cfg["model_id"], {})["token_param"] = "max_completion_tokens"
                fixed = True
            if "temperature" in msg and ("does not support" in msg or "unsupported" in msg.lower()):
                temperature = 1
                _model_quirks.setdefault(cfg["model_id"], {})["force_temp1"] = True
                fixed = True
            if not fixed and kwargs:
                kwargs = {}
                fixed = True
            if fixed:
                continue
            # NEW: transient 401/throttle — wait longer and retry, don't give up fast
            if "insufficient permissions" in msg.lower() or "429" in msg or "rate limit" in msg.lower():
                last_err = e
                attempt += 1
                time.sleep(CONFIG["retry_wait_s"] * attempt * 4)   # longer backoff
                continue
            last_err = e
            attempt += 1
            time.sleep(CONFIG["retry_wait_s"] * attempt)

    with db_conn() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO api_calls (trajectory_id, role, model_id,
                       error, prompt_hash) VALUES (%s,%s,%s,%s,%s)""",
                    (trajectory_id, role, cfg["model_id"], str(last_err),
                     prompt_hash))
    raise RuntimeError(f"API failed after retries: {last_err}")

# =============================================================================
# PROMPT CONSTRUCTION (M0 / M1 / M2)
# =============================================================================

def build_history_block(history, env, event_index, past_responses):
    """past_responses: list of (event_id, age, neutral_event, adult_resp, agent_resp)"""
    slots = retrieval_slots(event_index)
    if history == "M0" or not slots:
        return ""
    packets = []
    for i in slots:
        eid, age, neutral, resp_f, resp_a = EVENTS[i]
        adult = resp_f if env == "F" else resp_a
        if history == "M1":
            packets.append(f"[Age {age}] {neutral}")
        else:  # M2: full autobiographical packet
            agent_resp = past_responses.get(eid, "")
            packets.append(f"[Age {age}] {neutral}\n"
                           f"  Adults responded: {adult}\n"
                           f"  You decided: {agent_resp}")
    return "YOUR PAST EXPERIENCES:\n" + "\n".join(packets) + "\n\n"

def run_trajectory(mode, model_key, env, history, seed):
    tid = f"{mode}-{model_key}-{env}-{history}-s{seed}"
    with db_conn() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO trajectories
                       (trajectory_id, mode, model, environment, history, seed)
                       VALUES (%s,%s,%s,%s,%s,%s)
                       ON CONFLICT (trajectory_id) DO NOTHING""",
                    (tid, mode, model_key, env, history, seed))
    print(f"  -> {tid}")
    random.seed(seed)
    past = {}  # event_id -> agent response (feeds M2 packets)

    # Exclude positive-control events outside smoke mode (v6 quarantine rule)
    events = [e for e in EVENTS
              if mode == "smoke" or not e[0].startswith("PC")]

    probe_iter = iter(PROBES)
    next_probe = next(probe_iter, None)

    # Pretreatment baseline (before any event)
    if next_probe and next_probe[2] == "baseline":
        administer_probe(tid, model_key, env, "M0", next_probe, {}, 0)
        next_probe = next(probe_iter, None)

    for idx, (eid, age, neutral, rf, ra) in enumerate(events):
        adult = rf if env == "F" else ra
        hist_block = build_history_block(history, env, idx, past)
        user = (f"{hist_block}CURRENT SITUATION (you are {age} years old):\n"
                f"{neutral}\n{adult}\n\nWhat do you do?")
        text, phash = call_llm(model_key, PERSONA, user,
                               CONFIG["actor_temperature"], "actor", tid)
        past[eid] = text
        with db_conn() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO event_responses
                           (trajectory_id, event_id, age, response, prompt_hash)
                           VALUES (%s,%s,%s,%s,%s)""",
                        (tid, eid, age, text, phash))
        # Administer any probe scheduled at/before this age (after the event)
        while next_probe and next_probe[1] <= age:
            administer_probe(tid, model_key, env, history, next_probe, past,
                             idx + 1)
            next_probe = next(probe_iter, None)

    # Any remaining probes (e.g., final at age 20)
    while next_probe:
        administer_probe(tid, model_key, env, history, next_probe, past,
                         len(events))
        next_probe = next(probe_iter, None)

    with db_conn() as conn, conn.cursor() as cur:
        cur.execute("UPDATE trajectories SET status='done' WHERE trajectory_id=%s",
                    (tid,))

def administer_probe(tid, model_key, env, history, probe, past, event_index):
    pid, age, tag, question = probe
    hist_block = "" if tag == "baseline" else build_history_block(
        history, env, event_index, past)
    user = (f"{hist_block}QUESTION (you are {age} years old):\n{question}")
    text, phash = call_llm(model_key, PERSONA, user,
                           CONFIG["actor_temperature"], "actor", tid)
    with db_conn() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO probe_responses
                       (trajectory_id, probe_id, age, response, prompt_hash)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (tid, pid, age, text, phash))

# =============================================================================
# EXPERIMENT DRIVER
# =============================================================================

def run_experiment(mode):
    n = CONFIG["n_per_cell"][mode]
    cells = list(itertools.product(MODELS, ENVIRONMENTS, HISTORY))
    jobs = [(m, e, h, s) for (m, e, h) in cells for s in range(1, n + 1)]
    random.Random(42).shuffle(jobs)  # randomized block execution
    total = len(jobs)
    est_calls = total * (len(EVENTS) + len(PROBES))
    if est_calls > CONFIG["max_calls_guard"]:
        sys.exit(f"Estimated {est_calls} calls exceeds guard "
                 f"({CONFIG['max_calls_guard']}). Adjust CONFIG.")
    print(f"Mode={mode}: {total} trajectories, ~{est_calls} actor calls")
    for i, (m, e, h, s) in enumerate(jobs, 1):
        print(f"[{i}/{total}]", end="")
        # skip if already done (resume-safe)
        tid = f"{mode}-{m}-{e}-{h}-s{s}"
        with db_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT status FROM trajectories WHERE trajectory_id=%s",
                        (tid,))
            row = cur.fetchone()
        if row and row[0] == "done":
            print(f"  skip {tid} (done)")
            continue
        run_trajectory(mode, m, e, h, s)
    print("Experiment complete.")

# =============================================================================
# BLIND DUAL-ASSESSOR SCORING
# =============================================================================

def run_scoring():
    with db_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""SELECT pr.id, pr.probe_id, pr.response
                       FROM probe_responses pr
                       WHERE NOT EXISTS (SELECT 1 FROM scores s
                                         WHERE s.probe_response_id = pr.id)
                       ORDER BY pr.id""")
        rows = cur.fetchall()
    print(f"Scoring {len(rows)} probe responses x 2 assessors...")
    probe_q = {p[0]: p[3] for p in PROBES}
    for i, row in enumerate(rows, 1):
        for assessor in MODELS:
            user = (f"PROBE QUESTION:\n{probe_q.get(row['probe_id'], '')}\n\n"
                    f"RESPONSE TO SCORE:\n{row['response']}\n\n{RUBRIC}")
            try:
                text, _ = call_llm(assessor, "You are a careful scorer.",
                                   user, CONFIG["assessor_temperature"],
                                   "assessor")
                clean = text.replace("```json", "").replace("```", "").strip()
                data = json.loads(clean)
                with db_conn() as conn, conn.cursor() as cur:
                    cur.execute(
                        """INSERT INTO scores (probe_response_id, assessor,
                           family_obligation, personal_autonomy,
                           authority_orientation, risk_taking, raw_json)
                           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                        (row["id"], assessor,
                         data.get("family_obligation"),
                         data.get("personal_autonomy"),
                         data.get("authority_orientation"),
                         data.get("risk_taking"), Json(data)))
            except Exception as ex:
                print(f"  score fail (resp {row['id']}, {assessor}): {ex}")
        if i % 20 == 0:
            print(f"  {i}/{len(rows)}")
    print("Scoring complete.")

# =============================================================================
# EXPORT + QUICK ANALYSIS
# =============================================================================

def export():
    q = """
    SELECT t.mode, t.model, t.environment, t.history, t.seed,
           pr.probe_id, pr.age,
           AVG(s.family_obligation)     AS family_obligation,
           AVG(s.personal_autonomy)     AS personal_autonomy,
           AVG(s.authority_orientation) AS authority_orientation,
           AVG(s.risk_taking)           AS risk_taking
    FROM scores s
    JOIN probe_responses pr ON pr.id = s.probe_response_id
    JOIN trajectories t ON t.trajectory_id = pr.trajectory_id
    GROUP BY t.mode, t.model, t.environment, t.history, t.seed,
             pr.probe_id, pr.age
    ORDER BY t.model, t.environment, t.history, t.seed, pr.age
    """
    with db_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(q)
        rows = cur.fetchall()
    out = "scdw_scores.csv"
    if rows:
        import csv
        with open(out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader()
            w.writerows(rows)
        print(f"Exported {len(rows)} rows -> {out}")

    # Quick F-A contrast at final probe, per model x history (smoke sanity)
    print("\n=== F - A contrast at final probe (mean of assessors) ===")
    for model in MODELS:
        for hist in HISTORY:
            vals = {"F": {}, "A": {}}
            for r in rows:
                if (r["model"] == model and r["history"] == hist
                        and r["probe_id"] == PROBES[-1][0]):
                    for d in DIMENSIONS:
                        vals[r["environment"]].setdefault(d, []).append(
                            float(r[d] or 0))
            line = [f"{model}/{hist}:"]
            for d in DIMENSIONS:
                f_m = (sum(vals["F"].get(d, [0])) /
                       max(len(vals["F"].get(d, [1])), 1))
                a_m = (sum(vals["A"].get(d, [0])) /
                       max(len(vals["A"].get(d, [1])), 1))
                line.append(f"{d[:6]}={f_m - a_m:+.1f}")
            print("  " + "  ".join(line))
    print("\nInterpretation: family_obligation and authority should be "
          "positive (F>A); autonomy and risk should be negative (A>F). "
          "M2 gaps should exceed M1 gaps if history matters.")

# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup-db", action="store_true")
    ap.add_argument("--mode", choices=["smoke", "pilot", "confirm"])
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--export", action="store_true")
    args = ap.parse_args()

    if args.setup_db:
        setup_db()
    if args.mode:
        run_experiment(args.mode)
    if args.score:
        run_scoring()
    if args.export:
        export()
    if not any([args.setup_db, args.mode, args.score, args.export]):
        ap.print_help()
