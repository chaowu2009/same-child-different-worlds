"""
run_all.py — One-command, fully resumable SCDW pipeline orchestrator.

Runs every stage in order:
    1. setup-db
    2. confirmatory simulation  (mode configurable)
    3. blind dual-assessor scoring
    4. export + quick analysis

If it stops for ANY reason (API rate limit, network drop, power loss, Ctrl-C),
just run the SAME command again:

    py run_all.py

It resumes exactly where it left off:
    - completed trajectories are skipped (tracked in the trajectories table)
    - completed scoring is skipped (only unscored probe responses are scored)
    - completed stages are skipped (tracked in a pipeline_state table)

Options:
    py run_all.py --mode smoke      # 12 trajectories (default for a test)
    py run_all.py --mode pilot      # 36 trajectories
    py run_all.py --mode confirm    # full run (uses CONFIG n_per_cell)
    py run_all.py --reset           # clear pipeline_state (does NOT delete data)

This wrapper imports run_scdw.py, so keep both files in the same folder.
"""

import os
import sys
import time
import argparse
import traceback

import run_scdw as R   # your existing experiment module

# How long to wait when an API rate limit / transient error stops a stage,
# before this wrapper retries the whole stage. Exponential up to a cap.
BACKOFF_START_S = 30
BACKOFF_CAP_S = 900          # 15 minutes
MAX_STAGE_RETRIES = 1000     # effectively "keep trying"; Ctrl-C to stop

STAGES = ["setup_db", "simulate", "score", "export"]


# ---------------------------------------------------------------------------
# Pipeline state: a tiny table so we remember which stages are finished.
# ---------------------------------------------------------------------------

def ensure_state_table():
    with R.db_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_state (
                stage TEXT PRIMARY KEY,
                mode TEXT,
                status TEXT,
                updated_at TIMESTAMPTZ DEFAULT now()
            )
        """)


def stage_status(stage):
    with R.db_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT status FROM pipeline_state WHERE stage=%s", (stage,))
        row = cur.fetchone()
    return row[0] if row else None


def mark_stage(stage, status, mode):
    with R.db_conn() as conn, conn.cursor() as cur:
        cur.execute("""
            INSERT INTO pipeline_state (stage, mode, status, updated_at)
            VALUES (%s,%s,%s, now())
            ON CONFLICT (stage) DO UPDATE
              SET status=EXCLUDED.status, mode=EXCLUDED.mode, updated_at=now()
        """, (stage, mode, status))


def reset_state():
    with R.db_conn() as conn, conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS pipeline_state")
    print("pipeline_state cleared. Your data (trajectories/scores) is untouched.")


# ---------------------------------------------------------------------------
# Rate-limit-aware stage runner: retries the whole stage with backoff.
# Because each underlying stage is itself resume-safe, retrying is cheap:
# it only does the work that remains.
# ---------------------------------------------------------------------------

def is_rate_limit(err_text):
    t = err_text.lower()
    return any(k in t for k in [
        "rate limit", "429", "too many requests", "quota",
        "overloaded", "timeout", "connection", "temporarily", "503", "502"])


def run_stage_with_resume(stage, fn, mode):
    """Run one stage function, retrying on rate-limit/transient errors."""
    if stage_status(stage) == "done":
        print(f"[skip] stage '{stage}' already done.")
        return
    backoff = BACKOFF_START_S
    for attempt in range(1, MAX_STAGE_RETRIES + 1):
        try:
            print(f"\n===== STAGE: {stage} (attempt {attempt}) =====")
            fn()
            mark_stage(stage, "done", mode)
            print(f"[ok] stage '{stage}' complete.")
            return
        except KeyboardInterrupt:
            print("\nInterrupted by user. Rerun the same command to resume.")
            sys.exit(1)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            mark_stage(stage, "in_progress", mode)
            if is_rate_limit(err):
                print(f"[rate-limit/transient] {err}")
                print(f"  waiting {backoff}s, then resuming stage '{stage}' "
                      f"(only remaining work will run)...")
                try:
                    time.sleep(backoff)
                except KeyboardInterrupt:
                    print("\nInterrupted during backoff. Rerun to resume.")
                    sys.exit(1)
                backoff = min(backoff * 2, BACKOFF_CAP_S)
                continue
            else:
                # A real (non-transient) error: show it and stop so the user
                # can fix it. Rerunning after the fix will resume.
                print(f"[error] stage '{stage}' failed with a non-transient "
                      f"error:\n{err}")
                traceback.print_exc()
                print("\nFix the issue above, then rerun the same command to "
                      "resume from here.")
                sys.exit(1)
    print(f"[give-up] stage '{stage}' exceeded {MAX_STAGE_RETRIES} retries.")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["smoke", "pilot", "confirm"],
                    default="smoke")
    ap.add_argument("--reset", action="store_true",
                    help="clear pipeline_state (keeps all data)")
    args = ap.parse_args()

    # setup_db must be able to run before the state table exists
    R.setup_db()
    ensure_state_table()

    if args.reset:
        reset_state()
        ensure_state_table()

    mode = args.mode
    print(f"\n########## SCDW pipeline — mode='{mode}' ##########")
    print("Resumable: if this stops, rerun the exact same command.\n")

    # Stage 1: setup_db (idempotent; mark done immediately)
    run_stage_with_resume("setup_db", R.setup_db, mode)

    # Stage 2: simulation (resume-safe internally: skips done trajectories)
    run_stage_with_resume("simulate", lambda: R.run_experiment(mode), mode)

    # Stage 3: scoring (resume-safe: only scores unscored responses)
    run_stage_with_resume("score", R.run_scoring, mode)

    # Stage 4: export + quick analysis
    run_stage_with_resume("export", R.export, mode)

    print("\n########## PIPELINE COMPLETE ##########")
    print("If you later add trajectories or change mode, run:")
    print("    py run_all.py --reset --mode <mode>")
    print("to re-open the stage tracker (data is preserved).")


if __name__ == "__main__":
    main()
