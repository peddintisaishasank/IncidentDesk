import re
def enrich(s,patterns):
    return s+" "+" ".join((" flag"+k.replace("-",""))*8 for k,p in patterns.items() if re.search(p,s,re.I))

from pathlib import Path
import json
from functools import lru_cache

def infer(text,data):
    text=enrich(text,data.get("patterns",{}))
    from sklearn.feature_extraction.text import TfidfVectorizer
    import numpy as np
    v=TfidfVectorizer(ngram_range=(1,2),stop_words="english",sublinear_tf=True,vocabulary=data["vocab"])
    v.idf_=np.array(data["idf"])
    x=v.transform([text])
    scores=x@np.array(data["w"]).T+data["b"]
    return [k for k,s in zip(data["classes"],scores[0]) if s>0] if x.nnz else []

@lru_cache(maxsize=1)
def packaged():
    return json.loads(Path(__file__).with_name("tag_model.json").read_text())

def suggest(text):
    return infer(text,packaged())
