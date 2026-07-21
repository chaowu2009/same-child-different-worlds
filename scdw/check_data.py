"""
check_data.py — Verify confirmatory dataset integrity before analysis.
Run:  py check_data.py
"""
import run_scdw as r

conn = r.db_conn()
cur = conn.cursor()

print("=" * 60)
print("1. DUPLICATE PROBE RESPONSES (same trajectory + probe)")
print("=" * 60)
cur.execute("""
    SELECT trajectory_id, probe_id, count(*)
    FROM probe_responses
    WHERE trajectory_id LIKE 'confirm-%'
    GROUP BY trajectory_id, probe_id
    HAVING count(*) > 1
    ORDER BY count(*) DESC
""")
dups = cur.fetchall()
print(f"Duplicate (trajectory, probe) pairs: {len(dups)}")
for t, p, n in dups[:20]:
    print(f"  {t}  {p}: {n} copies")

print()
print("=" * 60)
print("2. PROBE RESPONSES WITH MORE THAN 2 SCORES")
print("=" * 60)
cur.execute("""
    SELECT probe_response_id, count(*)
    FROM scores
    GROUP BY probe_response_id
    HAVING count(*) > 2
    ORDER BY count(*) DESC
""")
over = cur.fetchall()
print(f"Responses with >2 scores: {len(over)}")
for pid, n in over[:20]:
    print(f"  response {pid}: {n} scores")

print()
print("=" * 60)
print("3. CELL BALANCE (each cell should be n=25)")
print("=" * 60)
cur.execute("""
    SELECT model, environment, history, count(*)
    FROM trajectories
    WHERE mode='confirm' AND status='done'
    GROUP BY model, environment, history
    ORDER BY model, environment, history
""")
cells = cur.fetchall()
print(f"Cells found: {len(cells)} (expected 12)")
bad = 0
for m, e, h, n in cells:
    flag = "" if n == 25 else "  <-- NOT 25"
    if n != 25:
        bad += 1
    print(f"  {m:9} {e} {h}  n={n}{flag}")

print()
print("=" * 60)
print("4. ROW COUNTS")
print("=" * 60)
cur.execute("SELECT count(*) FROM probe_responses WHERE trajectory_id LIKE 'confirm-%'")
print(f"Total confirm probe responses: {cur.fetchone()[0]}")
cur.execute("SELECT count(*) FROM scores s JOIN probe_responses pr ON pr.id=s.probe_response_id WHERE pr.trajectory_id LIKE 'confirm-%'")
print(f"Total scores on confirm responses: {cur.fetchone()[0]}")
cur.execute("SELECT count(DISTINCT trajectory_id) FROM probe_responses WHERE trajectory_id LIKE 'confirm-%'")
print(f"Distinct confirm trajectories with probes: {cur.fetchone()[0]}")

print()
print("=" * 60)
print("SUMMARY")
print("=" * 60)
if len(dups) == 0 and len(over) == 0 and bad == 0:
    print("CLEAN. Safe to run analyze_confirmatory.py")
else:
    print("ISSUES FOUND:")
    if dups:
        print(f"  - {len(dups)} duplicate probe-response pairs (need dedup)")
    if over:
        print(f"  - {len(over)} responses with >2 scores (need dedup)")
    if bad:
        print(f"  - {bad} cells are not n=25 (check failed/replaced trajectories)")
    print("Do not analyze until these are resolved.")

cur.close()
conn.close()
