"""Local advisory predictions using the fixed benchmark pipelines."""
import hashlib, io, json, logging
from pathlib import Path
from functools import lru_cache
import joblib
import pandas as pd

ROOT=Path(__file__).resolve().parent
DIGESTS={
    "tickets":"951dd1a22c625a2b2719951a39d9a8837f6d0ea1544915f24c993f2c5ebc657c",
    "extra":"54cfa8833c88adab7ab4ae126979176e3db4f63a2a220defaaf9b7cf515da57e"
}
OPTIONS=json.loads((ROOT/"options.json").read_text())

@lru_cache(maxsize=2)
def pipeline(name):
    raw=(ROOT/"Study"/(name+".joblib")).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DIGESTS[name]:
        raise ValueError("Model checksum mismatch")
    return joblib.load(io.BytesIO(raw))

def validate(fields):
    if fields is None:
        return
    if set(fields)!=set(OPTIONS):
        raise ValueError("Supply all ten ServiceNow fields or omit metadata")
    for key,values in OPTIONS.items():
        if fields[key] not in values:
            raise ValueError("Unsupported ServiceNow value for "+key)

def advise(log,context):
    results={}
    if context.get("ticket"):
        try:
            model=pipeline("tickets")
            x=model[0].transform([log])
            route=str(model[-1].predict(x)[0]) if x.nnz else "No known terms"
            results["Ticket routing · Linear SVM"]=route
        except Exception:
            logging.exception("Ticket model unavailable")
            results["Ticket routing · Linear SVM"]="Model unavailable"
    fields=context.get("servicenow")
    if fields:
        try:
            validate(fields)
            model=pipeline("extra")
            data=pd.DataFrame([fields],columns=model.feature_names_in_)
            prediction=model.predict(data)[0]
            results["Reassignment · Extra Trees"]={"reassigned":"Reassignment predicted","unchanged":"No reassignment predicted"}[prediction]
        except Exception:
            logging.exception("Reassignment model unavailable")
            results["Reassignment · Extra Trees"]="Model unavailable"
    return results
