"""
analyze_pilot.py — Compute trajectory-level variance and n_final from the
variance pilot, per SCDW v6 Section 3.3.

USAGE:
    py analyze_pilot.py           # reads from the scdw database
    py analyze_pilot.py --mode pilot

Outputs:
    - pooled within-cell SD per dimension at age 20
    - s_hat (largest of the four)
    - n_final via the frozen v6 formula
    - a go / caution / stop recommendation
"""

import os
import sys
import math
import argparse
from statistics import mean, pstdev
from collections import defaultdict

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    sys.exit("Run:  pip install psycopg2-binary python-dotenv")

DIMENSIONS = ["family_obligation", "personal_autonomy",
              "authority_orientation", "risk_taking"]

# The final probe id / age that defines the primary endpoint.
# Update these if your frozen battery uses different identifiers.
FINAL_PROBE_AGE = 20


def db_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "scdw"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )


def fetch_endpoint_scores(mode):
    """Return {(model, env, history): {dimension: [trajectory_means]}}.

    Each trajectory contributes ONE value per dimension: the mean of the two
    assessors' scores at the final (age-20) probe. Trajectory is the unit.
    """
    q = """
    SELECT t.trajectory_id, t.model, t.environment, t.history,
           AVG(s.family_obligation)     AS family_obligation,
           AVG(s.personal_autonomy)     AS personal_autonomy,
           AVG(s.authority_orientation) AS authority_orientation,
           AVG(s.risk_taking)           AS risk_taking
    FROM scores s
    JOIN probe_responses pr ON pr.id = s.probe_response_id
    JOIN trajectories t ON t.trajectory_id = pr.trajectory_id
    WHERE t.mode = %s AND pr.age = %s
    GROUP BY t.trajectory_id, t.model, t.environment, t.history
    """
    cells = defaultdict(lambda: defaultdict(list))
    with db_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(q, (mode, FINAL_PROBE_AGE))
        rows = cur.fetchall()
    for r in rows:
        key = (r["model"], r["environment"], r["history"])
        for d in DIMENSIONS:
            if r[d] is not None:
                cells[key][d].append(float(r[d]))
    return cells, len(rows)


def pooled_sd(cells, dimension):
    """Pooled within-cell SD for one dimension across all cells."""
    numer, denom = 0.0, 0
    per_cell = []
    for key, dims in cells.items():
        vals = dims.get(dimension, [])
        if len(vals) >= 2:
            v = pstdev(vals)  # population SD within the cell
            per_cell.append((key, len(vals), v))
            numer += (len(vals) - 1) * (v ** 2)
            denom += (len(vals) - 1)
    pooled = math.sqrt(numer / denom) if denom > 0 else float("nan")
    return pooled, per_cell


def n_final_from_s(s_hat, target_halfwidth=12.0, floor=25, cap=35):
    """v6 formula: n_final = max(floor, ceil((3.92 * s_hat / target)^2))."""
    if math.isnan(s_hat):
        return None
    raw = math.ceil((3.92 * s_hat / target_halfwidth) ** 2)
    n = max(floor, raw)
    return n, raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="pilot")
    ap.add_argument("--target", type=float, default=12.0,
                    help="target H2 95%% CI half-width in raw points")
    args = ap.parse_args()

    cells, n_rows = fetch_endpoint_scores(args.mode)
    if n_rows == 0:
        sys.exit(f"No scored age-{FINAL_PROBE_AGE} data for mode='{args.mode}'. "
                 f"Run the pilot and scoring first.")

    print(f"\n=== Variance pilot analysis (mode='{args.mode}') ===")
    print(f"Trajectories with final-probe scores: {n_rows}")
    print(f"Cells populated: {len(cells)} (expected 12)\n")

    sds = {}
    print(f"{'Dimension':<24} {'PooledSD':>9} {'cells>=2':>9}")
    print("-" * 44)
    for d in DIMENSIONS:
        pooled, per_cell = pooled_sd(cells, d)
        sds[d] = pooled
        print(f"{d:<24} {pooled:>9.2f} {len(per_cell):>9}")

    valid = [v for v in sds.values() if not math.isnan(v)]
    if not valid:
        sys.exit("\nNot enough within-cell replication to estimate SD. "
                 "Need >=2 trajectories per cell. Re-run pilot with more seeds.")

    s_hat = max(valid)
    worst_dim = max(sds, key=lambda k: (sds[k] if not math.isnan(sds[k]) else -1))
    print(f"\ns_hat (largest pooled SD) = {s_hat:.2f}  [{worst_dim}]")

    result = n_final_from_s(s_hat, target_halfwidth=args.target)
    if result is None:
        sys.exit("Could not compute n_final.")
    n_final, raw = result

    print(f"\nTarget H2 95% CI half-width: +/- {args.target:.0f} raw points")
    print(f"Formula raw n = ceil((3.92 * {s_hat:.2f} / {args.target:.0f})^2) = {raw}")
    print(f"n_final = max(25, {raw}) = {n_final} per cell")
    print(f"Total confirmatory trajectories = 12 x {n_final} = {12 * n_final}")

    print("\n=== RECOMMENDATION ===")
    if n_final <= 25:
        print("GO. Variance is low; N=25 per cell (300 total) is sufficient.")
    elif n_final <= 35:
        print(f"GO with larger N. Freeze N={n_final} per cell "
              f"({12*n_final} total) before confirmatory run.")
    else:
        print(f"STOP. Formula wants N={n_final} (> 35 cap). Variance is too "
              f"high for the precision target. Options:\n"
              f"  - tighten the instrument (clearer rubric anchors)\n"
              f"  - strengthen the manipulation (more directive adult responses)\n"
              f"  - relax the precision target (larger --target)\n"
              f"  - accept wider CIs and document as a limitation")

    # Quick directional sanity check on the pilot means
    print("\n=== Pilot F-A contrast at final probe (sanity, not inference) ===")
    for model in sorted(set(k[0] for k in cells)):
        for hist in ["M0", "M1", "M2"]:
            parts = []
            for d in DIMENSIONS:
                f_vals = cells.get((model, "F", hist), {}).get(d, [])
                a_vals = cells.get((model, "A", hist), {}).get(d, [])
                if f_vals and a_vals:
                    parts.append(f"{d[:6]}={mean(f_vals)-mean(a_vals):+.1f}")
            if parts:
                print(f"  {model}/{hist}:  " + "  ".join(parts))


if __name__ == "__main__":
    main()
