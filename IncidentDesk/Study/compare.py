import os
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import json,re,joblib,duckdb
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_pipeline,FeatureUnion
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier
from sklearn.naive_bayes import ComplementNB
from sklearn.tree import DecisionTreeClassifier
from sklearn.svm import LinearSVC
from sklearn.dummy import DummyClassifier
from sklearn.metrics import classification_report,accuracy_score,f1_score,confusion_matrix
from sklearn.base import clone
from pathlib import Path

cols=['category','subcategory','u_symptom','contact_type','location','impact','urgency','assignment_group','hour','weekday']
def itsm():
    df=pd.read_csv('uci.zip',low_memory=False)
    df['t']=pd.to_datetime(df.sys_updated_at,dayfirst=True)
    df=df.sort_values(['number','t','sys_mod_count'],kind='stable')
    d=df.drop_duplicates('number').set_index('number').copy()
    d=d[d.incident_state.isin(['New','Active']) & (d.reassignment_count==0)].copy()
    d['y']=np.where(df.groupby('number').reassignment_count.max().loc[d.index]>0,'reassigned','unchanged')
    d['hour']=d.t.dt.hour.astype(str)
    d['weekday']=d.t.dt.dayofweek.astype(str)
    end=df.groupby('number').t.max().loc[d.index]
    first=pd.Timestamp('2016-04-21')
    second=pd.Timestamp('2016-05-11')
    a=(end<first)
    b=(d.t>=first)&(end<second)
    ab=end<second
    c=d.t>=second
    print('eligible',len(d),'first and last',d.t.min(),d.t.max())
    return [(d.loc[m,cols],d.loc[m,'y']) for m in [a,b,ab,c]],OneHotEncoder(handle_unknown='ignore')
def tickets():
    def read(part):
        d=duckdb.sql(f"select text,label from '{part}.parquet'").df()
        names=['Active Directory','Computer-Services','EOL','Fileservice','O365','Software','Support general']
        d['y']=d.label.map(dict(enumerate(names)))
        d['key']=d.text.map(lambda t: re.sub(r'\d+','#',' '.join(t.casefold().split())))
        return d.drop_duplicates('key')
    tr,te=read('train'),read('test')
    te=te[~te.key.isin(tr.key)]
    print('distinct',len(tr),len(te),te.y.value_counts())
    a,b=train_test_split(tr,test_size=.2,random_state=42,stratify=tr.y)
    return [(r.text,r.y) for r in [a,b,tr,te]],FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2,sublinear_tf=True))])
def compare(name,data):
    (a,b,ab,c),prep=data
    algs={'Majority':DummyClassifier(strategy='most_frequent'),'Logistic regression':LogisticRegression(C=3,max_iter=1000),'Linear SVM':LinearSVC(C=1,random_state=42,max_iter=5000),'Complement NB':ComplementNB(),'Decision tree':DecisionTreeClassifier(min_samples_leaf=3,random_state=42),'Random forest':RandomForestClassifier(n_estimators=120,min_samples_leaf=2,random_state=42,n_jobs=2),'Extra trees':ExtraTreesClassifier(n_estimators=120,min_samples_leaf=2,random_state=42,n_jobs=2)}
    scores={}
    result={'sizes':[len(y) for x,y in (a,b,ab,c)],'scores':scores}
    for phase,(x,y),(u,v) in [('validation',a,b),('test',ab,c)]:
        feature=clone(prep)
        xx=feature.fit_transform(x)
        uu=feature.transform(u)
        for label,est in algs.items():
            model=clone(est).fit(xx,y)
            pred=model.predict(uu)
            metrics={'accuracy':accuracy_score(v,pred),'macro_f1':f1_score(v,pred,average='macro',zero_division=0),'correct':int(sum(v==pred))}
            scores.setdefault(label,{})[phase]=metrics
            print(name,phase,label,round(metrics['accuracy'],4),round(metrics['macro_f1'],4),flush=True)
            if phase=='test' and label==winner:
                result['classes']=model.classes_.tolist()
                result['report']=classification_report(v,pred,output_dict=True,zero_division=0)
                result['confusion']=confusion_matrix(v,pred,labels=model.classes_).tolist()
                joblib.dump(make_pipeline(feature,model),name+'.joblib',compress=3)
                assert np.array_equal(joblib.load(name+'.joblib').predict(u),pred)
                pd.DataFrame({'actual':v.to_numpy(),'predicted':pred}).to_csv(name+'-predictions.csv',index=False)
        if phase=='validation':
            winner=max(algs,key=lambda k:(scores[k][phase]['accuracy'],scores[k][phase]['macro_f1']))
            result['selected']=winner
            print('selected',winner)
    Path(name+'.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':
    compare('tickets',tickets())
    compare('incidents',itsm())
