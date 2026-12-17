"""Local smoke load with isolated state and no provider requests."""
import os, tempfile, time, statistics
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from fastapi.testclient import TestClient
with patch("dotenv.load_dotenv"), patch.dict(os.environ,{},clear=True):
    import agent,worker
    with tempfile.TemporaryDirectory() as d:
        agent.DB=d+"/bench.db"
        client=TestClient(agent.app,headers={"Authorization":"Bearer "+agent.ADMIN})
        def send(n):
            start=time.perf_counter()
            r=client.post("/queue",json={"log":"ERROR db timeout "+str(n%50)})
            r.raise_for_status()
            return 1000*(time.perf_counter()-start)
        with ThreadPoolExecutor(8) as pool:
            elapsed=sorted(pool.map(send,range(200)))
        processed=sum(1 for _ in iter(worker.once,False))
        rows=client.get("/incidents").json()["items"]
        assert processed==len(rows)==50 and all(r["hits"]==4 and r["report"] for r in rows)
        print("200 events / 8 concurrent clients / 50 reports / p95 %.1f ms enqueue"%elapsed[189])
