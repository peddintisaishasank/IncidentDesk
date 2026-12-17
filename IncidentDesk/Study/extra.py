from compare import itsm,ExtraTreesClassifier,make_pipeline,joblib,np,accuracy_score,f1_score
if __name__=='__main__':
    (_,_,(x,y),(u,v)),prep=itsm()
    m=make_pipeline(prep,ExtraTreesClassifier(n_estimators=120,min_samples_leaf=2,random_state=42,n_jobs=2)).fit(x,y)
    p=m.predict(u)
    print(accuracy_score(v,p),f1_score(v,p,average='macro'))
    joblib.dump(m,'extra.joblib',compress=3)
    assert np.array_equal(joblib.load('extra.joblib').predict(u),p)
