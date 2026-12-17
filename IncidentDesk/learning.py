"""Train an optional TF-IDF classifier from chronological human labels."""
import csv, sys, json
from pathlib import Path
from functools import lru_cache

def fit(rows):
    from sklearn.pipeline import make_pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    model=make_pipeline(TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True),
                        LogisticRegression(class_weight="balanced",max_iter=500))
    return model.fit([x for x,y in rows],[y for x,y in rows])

@lru_cache(maxsize=1)
def load(path):
    return fit(json.loads(Path(path).read_text(encoding="utf8")))

def predict(path,text,default):
    if not path:
        return default
    model=load(path)
    if not model[0].transform([text]).nnz:
        return default
    return str(model.predict([text])[0])

def evaluate(source,destination):
    from sklearn.metrics import classification_report
    from agent import summarize,classify
    unique={}
    with open(source,encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            x,y=summarize(row["log"]),row["category"].strip()
            if not y or len(y)>60 or unique.setdefault(x,y)!=y:
                raise ValueError("Missing, long or conflicting labels")
    rows=list(unique.items())
    cut=int(.8*len(rows))
    train,test=rows[:cut],rows[cut:]
    if len(set(y for x,y in train))<2 or not test:
        raise ValueError("Need at least two training classes and a holdout")
    model=fit(train)
    texts,labels=zip(*test)
    print("Training",cut,"Holdout",len(test))
    for name,pred in [("Rules",[classify(x)[0] for x in texts]),("TF-IDF",model.predict(texts))]:
        print(name,classification_report(labels,pred,zero_division=0))
    Path(destination).write_text(json.dumps(rows),encoding="utf8")

if __name__=="__main__":
    evaluate(*sys.argv[1:])
