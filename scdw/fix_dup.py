"""
fix_dup.py — Remove orphaned duplicate probe responses left by a pre-patch
crash/resume. Keeps the NEWEST copy of each (trajectory, probe) pair and its
scores; deletes older copies and their scores.

Run:  py fix_dup.py            (dry run: shows what it would delete)
      py fix_dup.py --apply    (actually deletes)
"""
import sys
import run_scdw as r

apply = "--apply" in sys.argv

conn = r.db_conn()
cur = conn.cursor()

# Find duplicate (trajectory, probe) groups; keep MAX(id) = newest.
cur.execute("""
    SELECT trajectory_id, probe_id,
           array_agg(id ORDER BY id) AS ids
    FROM probe_responses
    WHERE trajectory_id LIKE 'confirm-%'
    GROUP BY trajectory_id, probe_id
    HAVING count(*) > 1
""")
groups = cur.fetchall()

if not groups:
    print("No duplicates found. Nothing to do.")
    cur.close(); conn.close(); sys.exit(0)

to_delete = []
for tid, pid, ids in groups:
    keep = ids[-1]          # newest id
    drop = ids[:-1]         # all older ids
    print(f"{tid} {pid}: keep id={keep}, delete ids={drop}")
    to_delete.extend(drop)

print(f"\nTotal probe_response rows to delete: {len(to_delete)}")

if not apply:
    print("\nDRY RUN. Re-run with --apply to delete these rows.")
    cur.close(); conn.close(); sys.exit(0)

# Delete scores first (FK), then the probe responses.
cur.execute("DELETE FROM scores WHERE probe_response_id = ANY(%s)", (to_delete,))
deleted_scores = cur.rowcount
cur.execute("DELETE FROM probe_responses WHERE id = ANY(%s)", (to_delete,))
deleted_probes = cur.rowcount
conn.commit()

print(f"Deleted {deleted_scores} score rows and {deleted_probes} probe rows.")
print("Done. Re-run check_data.py to confirm clean.")

cur.close()
conn.close()
