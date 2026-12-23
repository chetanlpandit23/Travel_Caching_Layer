import time
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db
from app.cache import cache

init_db()
client = TestClient(app)

for mode in [False, True]:
    cache.flushall()
    start = time.time()
    with ThreadPoolExecutor(max_workers=20) as ex:
        list(ex.map(lambda _: client.get(f"/tours?use_cache={str(mode).lower()}"), range(200)))
    total = time.time() - start
    avg_ms = (total / 200) * 1000
    rps = 200 / total
    label = "BEFORE (No Cache)" if not mode else "AFTER (With Cache)"
    print(f"{label} -> Total Time: {total:.2f}s | Avg Latency: {avg_ms:.1f}ms | Throughput: {rps:.1f} req/s")
