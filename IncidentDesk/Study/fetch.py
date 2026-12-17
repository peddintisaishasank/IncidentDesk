from urllib.request import urlretrieve
import hashlib
from pathlib import Path
for line in Path('hashes.txt').read_text().splitlines():
    expected,file=line.split()
    url='https://archive.ics.uci.edu/static/public/498/incident+management+process+enriched+event+log.zip' if file=='uci.zip' else 'https://huggingface.co/datasets/tasksource/it-support-tickets/resolve/main/data/'+file.split('.')[0]+'-00000-of-00001.parquet'
    if not Path(file).exists(): urlretrieve(url,file)
    if hashlib.sha256(Path(file).read_bytes()).hexdigest()!=expected: raise ValueError('Dataset version changed: '+file)
