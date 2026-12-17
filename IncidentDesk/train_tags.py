"""Rebuild the multi-label model from icco/postmortems at a pinned commit."""
import json, re, zipfile, sys, csv
from pathlib import Path
import yaml, numpy as np
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics import accuracy_score,f1_score,classification_report
from sklearn.model_selection import GroupKFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline
from agent import summarize
from tags import infer,enrich
commit="c3aedc5933266be0e37a3e44beb35ab97af3ed7c"
patterns={"cloud":"cloud|aws|azure|gcp|ec2","hardware":"hardware|power|disk|physical","security":"attack|breach|security|credential|unauthorized|exploit|malicious","automation":"automatic|automation|automated|script","cascading-failure":"cascad|chain reaction","config-change":"config|deployment|deployed|rollout","time":"clock|timestamp|leap second|time zone|ntp"}
def model():
    return make_pipeline(TfidfVectorizer(ngram_range=(1,2),stop_words="english",min_df=2,sublinear_tf=True),
                         OneVsRestClassifier(LogisticRegression(C=5,class_weight="balanced",max_iter=500)))
def main(path):
    z=zipfile.ZipFile(path)
    assert z.comment.decode()==commit
    rows=[]
    seen=set()
    for name in sorted(z.namelist()):
        if "/data/" not in name or not name.endswith(".md"): continue
        d=yaml.safe_load(z.read(name).decode().split("---\n",2)[1])
        if not d.get("summary"): continue
        text=summarize(d["summary"])
        if text in seen: continue
        seen.add(text)
        rows.append((d["uuid"],text,re.sub("[^a-z0-9]","",d["company"].lower()),d["categories"]))
    ids,x,groups,target=zip(*rows)
    original=np.array(x)
    x=np.array([enrich(s,patterns) for s in original])
    enc=MultiLabelBinarizer()
    y=enc.fit_transform(target)
    pred=np.zeros_like(y)
    base=np.zeros_like(y)
    folds=np.empty(len(x),int)
    for f,(a,b) in enumerate(GroupKFold(5).split(x,y,groups)):
        assert not set(np.array(groups)[a]) & set(np.array(groups)[b])
        pred[b]=model().fit(x[a],y[a]).predict(x[b])
        base[b]=y[a].mean(axis=0)>=.5
        folds[b]=f
    rules=np.array([[int(bool(re.search(patterns[k],s,re.I))) for k in enc.classes_] for s in original])
    details={"commit":commit,"reports":len(x),"company_groups":len(set(groups))}
    for k,p in [("model",pred),("majority",base),("keyword",rules)]:
        details[k]=dict(exact=accuracy_score(y,p),micro=f1_score(y,p,average="micro"),macro=f1_score(y,p,average="macro"),per_label_accuracy=float((y==p).mean()))
    details["scores"]=classification_report(y,pred,target_names=enc.classes_,output_dict=True,zero_division=0)
    Path("metrics.json").write_text(json.dumps(details,indent=2))
    print(details["reports"],details["company_groups"],details["model"],details["majority"],details["keyword"])
    print(classification_report(y,pred,target_names=enc.classes_,zero_division=0))
    with open("predictions.csv","w",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(["report_id","fold","actual","predicted"])
        for i,f,t,p in zip(ids,folds,enc.inverse_transform(y),enc.inverse_transform(pred)):
            writer.writerow([i,f,"|".join(t),"|".join(p)])
    vec,clf=model().fit(x,y)
    data=dict(patterns=patterns,vocab={k:int(v) for k,v in vec.vocabulary_.items()},idf=vec.idf_.tolist(),classes=list(enc.classes_),
              w=[m.coef_[0].tolist() for m in clf.estimators_],b=[float(m.intercept_[0]) for m in clf.estimators_])
    Path("tag_model.json").write_text(json.dumps(data))
    for s,p in zip(original,enc.inverse_transform(clf.predict(vec.transform(x)))):
        assert infer(s,data)==list(p)
if __name__=="__main__": main(sys.argv[1])
