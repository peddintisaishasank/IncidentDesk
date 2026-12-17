import sys,joblib,json,pandas as pd
from pathlib import Path
def route(text):
    if not text.strip(): raise ValueError('Enter a ticket description')
    pipeline=joblib.load(Path(__file__).with_name('tickets.joblib'))
    if not pipeline[0].transform([text]).nnz: return 'No known terms'
    return pipeline.predict([text])[0]
def reassign(fields):
    return {key:joblib.load(Path(__file__).with_name(key+'.joblib')).predict(pd.DataFrame([fields]))[0] for key in ('incidents','extra')}
if __name__=='__main__':
    if sys.argv[1]=='ticket': print(route(' '.join(sys.argv[2:])))
    elif sys.argv[1]=='incident': print(reassign(json.loads(Path(sys.argv[2]).read_text())))
    else: raise SystemExit('Use ticket or incident')
