"""Fill Redis with jobs in every registry, using the installed rq version.

Starts a real worker that stays busy on job-started, so the dashboard can be
checked against workers of a different rq version than its own. Wipes the
Redis database it connects to (localhost:6379, db 0): never run it against a
Redis that holds real data.
"""
import subprocess
import sys
import time
from datetime import timedelta

import redis
from rq import Queue

conn = redis.Redis()
conn.flushdb()
q = Queue("smoke", connection=conn)
idle_q = Queue("idle", connection=conn)

worker = subprocess.Popen(
    [sys.executable, "-m", "rq.cli", "worker", "--with-scheduler", "smoke"],
    stdout=open("/tmp/worker.log", "w"),
    stderr=subprocess.STDOUT,
)
time.sleep(2)

ok = q.enqueue("math.sqrt", 4, job_id="job-finished")
bad = q.enqueue("math.sqrt", -1, job_id="job-failed")
time.sleep(3)
slow = q.enqueue("time.sleep", 120, job_id="job-started")
q.enqueue("math.sqrt", 9, job_id="job-deferred", depends_on=slow)
q.enqueue_in(timedelta(hours=1), "math.sqrt", 16, job_id="job-scheduled")
idle_q.enqueue("math.sqrt", 25, job_id="job-queued")
c = idle_q.enqueue("math.sqrt", 36, job_id="job-canceled")
c.cancel()
time.sleep(3)
print("writer done; worker pid", worker.pid, flush=True)
