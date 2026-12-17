"""Forward new error lines from a local text file."""
import os,sys,time,re
from pathlib import Path
import httpx
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name(".env"))
token=os.environ["ADMIN_TOKEN"]
path=Path(sys.argv[1])
with httpx.Client(trust_env=False,timeout=180,headers={"Authorization":"Bearer "+token}) as client:
    with path.open(encoding="utf8",errors="replace") as f:
        f.seek(0,2)
        while True:
            line=f.readline()
            if not line:
                time.sleep(0.5)
                if f.tell()>path.stat().st_size:
                    f.seek(0)
                continue
            if re.search(r"error|critical|fatal|exception|timeout|failed",line,re.I):
                if len(line.encode())>100000:
                    print("Skipped oversized line")
                    continue
                response=client.post("http://127.0.0.1:"+os.getenv("PORT","8000")+"/queue",json={"log":line})
                response.raise_for_status()
                print(response.json()["id"])
