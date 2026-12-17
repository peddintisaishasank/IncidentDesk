import tempfile,os
from pathlib import Path
from unittest.mock import patch
import learning
with tempfile.TemporaryDirectory() as d,patch("dotenv.load_dotenv"),patch.dict(os.environ,{},clear=True):
    src,dst=Path(d)/"cases.csv",Path(d)/"train.json"
    src.write_text("log,category\n"+"".join(f"TLS expired {i},Certificate\nRedis timeout {i},Database\n" for i in range(10)))
    learning.evaluate(src,dst)
    assert learning.predict(dst,"TLS expired","Other")=="Certificate"
    assert learning.predict(dst,"zzzzz","Other")=="Other"
