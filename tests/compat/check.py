"""Check that rq-dashboard shows every job state written by populate.py.

Run with the dashboard's own rq version installed, after populate.py has run
in a separate environment (possibly a different rq version). Exits non-zero
if any check fails.
"""
import json

import redis
import rq

from rq_dashboard.cli import make_flask_app

app = make_flask_app(None, None, None, "")
app.testing = True
app.config["RQ_DASHBOARD_REDIS_URL"] = ["redis://127.0.0.1"]
app.redis_conn = redis.Redis()
c = app.test_client()
print("dashboard rq", rq.VERSION)
problems = []


def get(path):
    r = c.get(path)
    if r.status_code != 200:
        problems.append(f"GET {path} -> {r.status_code}")
        return None
    return json.loads(r.data) if path.endswith(".json") else r


w = get("/0/data/workers.json")
for wk in (w or {}).get("workers", []):
    print("worker", wk["state"], "current_job:", wk["current_job"] if wk["current_job"] == "idle" else wk["current_job"]["job_id"])
    if wk["current_job"] == "idle":
        problems.append("busy worker shows current_job=idle")

qs = get("/0/data/queues.json")
for qd in (qs or {}).get("queues", []):
    counts = {k: v for k, v in qd.items() if k.endswith("_count")}
    print("queue", qd["name"], counts)

expect = {
    ("smoke", "finished"): "job-finished",
    ("smoke", "failed"): "job-failed",
    ("smoke", "started"): "job-started",
    ("smoke", "deferred"): "job-deferred",
    ("smoke", "scheduled"): "job-scheduled",
    ("idle", "queued"): "job-queued",
    ("idle", "canceled"): "job-canceled",
}
for (qn, reg), jid in expect.items():
    d = get(f"/0/data/jobs/{qn}/{reg}/8/asc/1.json")
    ids = [j["id"] for j in (d or {}).get("jobs", [])]
    print(f"{qn}/{reg}:", ids)
    if jid not in ids:
        problems.append(f"{jid} missing from {qn}/{reg} (got {ids})")
    if get(f"/0/data/job/{jid}.json") is None:
        problems.append(f"job detail failed for {jid}")
for page in ["/0/view/workers", "/0/view/jobs/smoke/failed/8/asc/1", "/0/view/job/job-failed"]:
    get(page)

# Write paths: requeue the failed job, delete the finished one.
r = c.post("/job/job-failed/requeue")
print("requeue", r.status_code)
if r.status_code != 200:
    problems.append(f"requeue -> {r.status_code}")
r = c.post("/job/job-finished/delete")
print("delete", r.status_code)
if r.status_code != 200:
    problems.append(f"delete -> {r.status_code}")
leftover = sorted(k.decode() for k in app.redis_conn.keys("*job-finished*"))
print("keys left after delete:", leftover)
if leftover:
    problems.append(f"delete left keys behind: {leftover}")

print("PROBLEMS:" if problems else "OK: no problems")
for p in problems:
    print(" -", p)
raise SystemExit(1 if problems else 0)
