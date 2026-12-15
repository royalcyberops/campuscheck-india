"""Registry-derived labels are excluded from predictive features."""
import json
import sqlite3
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.svm import SVC
from sklearn.metrics import classification_report, confusion_matrix
from app.db import DATA
from app.matching import normalize

frame = pd.read_csv(DATA/"labelled_set.csv",keep_default_na=False)
with sqlite3.connect(DATA/"registry.sqlite") as db:
    frame.to_sql("labels",db,if_exists="replace",index=False)
features = frame.loc[:,"ugc":"redflags"].apply(lambda column: column.map({"pass":1,"fail":-1,"unknown":0})).astype(int)
target = (frame.label == "fake").astype(int)
groups = frame.name.map(normalize)
train,test = next(StratifiedGroupKFold(5,shuffle=True,random_state=23).split(features,target,groups))
X = features.drop(columns=["ugc","aicte"])
report = {"train":len(train),"test":len(test),"fake_test":int(target.iloc[test].sum()),"families":{},"models":{}}
for key in features:
    col = features[key].iloc[test]
    known = col!=0
    stats = {"measured":int(known.sum()),"fail":int((col<0).sum())}
    if known.any():
        stats["metrics"] = classification_report(target.iloc[test][known],(col[known]<0).astype(int),
                                                  labels=[0,1],output_dict=True,zero_division=0)
    report["families"][key] = stats

models = [
    ("Majority baseline",DummyClassifier(strategy="most_frequent"),{}),
    ("Logistic regression",LogisticRegression(class_weight="balanced",max_iter=1000),{"C":[0.1,1,10]}),
    ("Random forest",RandomForestClassifier(class_weight="balanced",random_state=23,n_estimators=80),{"max_depth":[2,5,None]}),
    ("Support vector machine",SVC(class_weight="balanced"),{"C":[0.1,1,10]})]
audit = []
for name,model,params in models:
    search = GridSearchCV(model,params,cv=StratifiedGroupKFold(3),scoring="f1_macro")
    search.fit(X.iloc[train],target.iloc[train],groups=groups.iloc[train])
    predicted = search.predict(X.iloc[test])
    actual = target.iloc[test].to_numpy()
    false_positive = test[(actual==0)&(predicted==1)]
    for i in false_positive:
        audit.append(dict(model=name,name=frame.name[i],state=frame.state[i],row=int(i)+2,
                          source=frame.source[i],review="pending"))
    report["models"][name] = dict(parameters=search.best_params_,
        matrix=confusion_matrix(actual,predicted,labels=[0,1]).tolist(),
        metrics=classification_report(actual,predicted,labels=[0,1],output_dict=True,zero_division=0),
        fake_precision_defined=bool(predicted.sum()))
report["audit"] = audit
(DATA/"evaluation.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print([(key,value["matrix"]) for key,value in report["models"].items()])
