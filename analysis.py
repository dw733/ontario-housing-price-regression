"""Housing estimates with an explicit feature boundary and untouched evaluation blocks."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator,RegressorMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression,Ridge
from sklearn.metrics import mean_absolute_error,root_mean_squared_error
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler

ROOT=Path(__file__).resolve().parent
from reporting import write_report
NUMERIC=["beds","baths","sqft","latitude","longitude"]
CATEGORICAL=["city","property_type"]
FEATURES=NUMERIC+CATEGORICAL
ALIASES={"property-beds":"beds","property-baths":"baths","property-sqft":"sqft",
         "bedrooms":"beds","bathrooms":"baths","square_feet":"sqft","property-type":"property_type",
         "property_type":"property_type","municipality":"city","sold-date":"sold_date"}
SEED=42

def prepare(raw):
    frame=raw.copy();frame.columns=frame.columns.str.strip().str.lower()
    frame=frame.rename(columns={k:v for k,v in ALIASES.items() if k in frame and v not in frame})
    if frame.columns.duplicated().any():raise ValueError("Duplicate normalized columns are not accepted.")
    required={"price","beds","baths","sqft","latitude","longitude"}
    if not required<=set(frame):raise ValueError("Required columns: "+", ".join(sorted(required)))
    for column in ["price",*NUMERIC]:
        frame[column]=pd.to_numeric(frame[column].astype(str).str.replace(r"[$,\s]","",regex=True),errors="coerce")
    for column in CATEGORICAL:
        if column not in frame:frame[column]="Unknown"
        frame[column]=frame[column].fillna("Unknown").astype(str).str.strip().replace("","Unknown")
    valid=np.isfinite(frame["price"]) & frame["price"].gt(0)
    valid &= frame.latitude.between(41,57) & frame.longitude.between(-95,-74)
    for column in ["beds","baths","sqft"]:
        frame.loc[~np.isfinite(frame[column]) | frame[column].lt(0),column]=np.nan
    cleaned=frame.loc[valid].drop_duplicates(subset=["price",*FEATURES]).reset_index(drop=True)
    if len(cleaned)<100:raise ValueError("At least 100 usable rows are required for four evaluation blocks.")
    return cleaned,{"input_rows":len(raw),"usable_rows":len(cleaned),
                    "removed_rows":len(raw)-len(cleaned),"features":FEATURES,
                    "ignored_columns":sorted(set(frame)-set(FEATURES)-{"price","sold_date"}),
                    "target":"price","price_semantics":"Source-defined price in CAD; confirm asking versus sold price before interpreting a real dataset."}

def split_blocks(frame):
    indices=np.arange(len(frame))
    if "sold_date" in frame and pd.to_datetime(frame.sold_date,errors="coerce").notna().all():
        dates=pd.to_datetime(frame.sold_date)
        # Same-date rows stay together; no date is shared across blocks.
        unique=np.sort(dates.unique())
        if len(unique)<20:raise ValueError("At least 20 distinct dates are needed for chronological evaluation.")
        cut=[unique[int(len(unique)*v)] for v in (.60,.75,.85)]
        blocks=[indices[dates<cut[0]],indices[(dates>=cut[0])&(dates<cut[1])],
                indices[(dates>=cut[1])&(dates<cut[2])],indices[dates>=cut[2]]]
        policy="Chronological date blocks; same-date observations stay together."
        groups=dates.astype(str).to_numpy()
    else:
        groups=(frame.latitude.round(1).astype(str)+":"+frame.longitude.round(1).astype(str)).to_numpy()
        if len(set(groups))<12:raise ValueError("Without sold_date, at least 12 geographic grid cells are required.")
        train,rest=next(GroupShuffleSplit(n_splits=1,test_size=.4,random_state=SEED).split(indices,groups=groups))
        val_local,tail_local=next(GroupShuffleSplit(n_splits=1,test_size=.625,random_state=SEED+1).split(rest,groups=groups[rest]))
        selection=rest[val_local];tail=rest[tail_local]
        cal_local,test_local=next(GroupShuffleSplit(n_splits=1,test_size=.6,random_state=SEED+2).split(tail,groups=groups[tail]))
        blocks=[train,selection,tail[cal_local],tail[test_local]]
        policy="Geographic holdout on 0.1-degree cells; cells never cross blocks. This tests geographic transfer, not future market timing."
    if min(map(len,blocks))<10:raise ValueError("Each block must contain at least 10 usable rows.")
    for i,a in enumerate(blocks):
        for b in blocks[i+1:]:
            if set(groups[a])&set(groups[b]):raise AssertionError("Evaluation groups overlap.")
    return dict(zip(["training","selection","calibration","test"],blocks)),policy

class AreaMedian(RegressorMixin,BaseEstimator):
    def fit(self,x,y):
        self.global_=float(np.median(y))
        self.values_=pd.DataFrame({"city":x["city"].to_numpy(),"price":np.asarray(y)}).groupby("city").price.median().to_dict()
        return self
    def predict(self,x):return x["city"].map(self.values_).fillna(self.global_).to_numpy()

def model_for(name,features=FEATURES):
    if name=="Global median":return DummyRegressor(strategy="median")
    if name=="City median":return AreaMedian()
    numeric=[c for c in NUMERIC if c in features];categories=[c for c in CATEGORICAL if c in features]
    transform=ColumnTransformer([
        ("numbers",make_pipeline(SimpleImputer(strategy="median",keep_empty_features=True),StandardScaler()),numeric),
        ("categories",OneHotEncoder(handle_unknown="ignore",sparse_output=False),categories)])
    model={"Linear regression":LinearRegression(),"Ridge":Ridge(alpha=10),
           "Random forest":RandomForestRegressor(n_estimators=160,min_samples_leaf=3,max_depth=12,random_state=SEED,n_jobs=1)}[name]
    return make_pipeline(transform,model)

def evaluate(frame,audit,source):
    blocks,policy=split_blocks(frame);x=frame[FEATURES];y=frame.price
    rows=[]
    for name in ["Global median","City median","Linear regression","Ridge","Random forest"]:
        fitted=model_for(name).fit(x.iloc[blocks["training"]],y.iloc[blocks["training"]])
        p=fitted.predict(x.iloc[blocks["selection"]])
        rows.append({"model":name,"selection_mae":float(mean_absolute_error(y.iloc[blocks["selection"]],p))})
    selected=min(rows,key=lambda r:r["selection_mae"])["model"]
    fit_indices=np.concatenate([blocks["training"],blocks["selection"]])
    fitted=model_for(selected).fit(x.iloc[fit_indices],y.iloc[fit_indices])
    calibration=fitted.predict(x.iloc[blocks["calibration"]])
    radius=float(np.quantile(np.abs(calibration-y.iloc[blocks["calibration"]]),.9,method="higher"))
    actual=y.iloc[blocks["test"]].to_numpy();prediction=fitted.predict(x.iloc[blocks["test"]])
    for row in rows:
        m=model_for(row["model"]).fit(x.iloc[fit_indices],y.iloc[fit_indices]);p=m.predict(x.iloc[blocks["test"]])
        row.update(test_mae=float(mean_absolute_error(actual,p)),test_rmse=float(root_mean_squared_error(actual,p)))
    cities=frame.iloc[fit_indices].groupby("city").price.agg(["size","median"])
    cases=[]
    for index,value,pred in zip(blocks["test"],actual,prediction):
        record=frame.iloc[index]
        count=int(cities.loc[record.city,"size"]) if record.city in cities.index else 0
        baseline=float(cities.loc[record.city,"median"]) if count else float(y.iloc[fit_indices].median())
        cases.append({"row":int(index),"city":record.city,"property_type":record.property_type,"actual":float(value),
                      "prediction":float(pred),"lower":max(0,float(pred-radius)),"upper":float(pred+radius),
                      "training_city_records":count,"city_median_baseline":baseline,
                      "review_required":count<10,"review_reason":"Fewer than 10 training/selection records in this city." if count<10 else "City support count passes the documented threshold."})
    errors=pd.DataFrame(cases);errors["absolute_error"]=np.abs(errors.prediction-errors.actual)
    city_errors=errors.groupby("city").agg(test_rows=("row","size"),mae=("absolute_error","mean")).reset_index().to_dict("records")
    ablations=[]
    if selected not in ["Global median","City median"]:
        for removed in FEATURES:
            features=[c for c in FEATURES if c!=removed]
            candidate=model_for(selected,features).fit(x.iloc[fit_indices][features],y.iloc[fit_indices])
            p=candidate.predict(x.iloc[blocks["test"]][features])
            ablations.append({"removed":removed,"test_mae":float(mean_absolute_error(actual,p)),
                              "change_from_selected_mae":float(mean_absolute_error(actual,p)-mean_absolute_error(actual,prediction))})
    return {"source":source,"audit":audit,"split_policy":policy,"split_rows":{k:len(v) for k,v in blocks.items()},
            "split_hashes":{k:hashlib.sha256(v.astype("int64").tobytes()).hexdigest() for k,v in blocks.items()},
            "selected":selected,"models":rows,"band_radius":radius,
            "band_coverage_pct":float(np.mean(np.abs(actual-prediction)<=radius)*100),"cases":cases,
            "city_errors":city_errors,"ablations":ablations,
            "limits":["A synthetic demo verifies the workflow; it supplies no evidence about Ontario market accuracy.",
                      "The symmetric 90th-percentile residual band has no guaranteed future coverage.",
                      "City support is a count, not a matched comparable-property appraisal.",
                      "Ablations are predeclared diagnostics of the fixed selected family; no model is chosen from their test scores.",
                      "Only an allowlist of pre-estimate features is used. Price-derived estimates and unknown fields are excluded."]}

def render(result,path):
    body="""<p class="notice warning" id="sourceNotice"></p><section class="panel"><h2>Inspect a held-out estimate</h2><label>Test record <select id="case"></select></label><div id="estimate"></div><p id="review" class="notice"></p></section>
    <section class="panel"><h2>Compare the baselines</h2><div id="models"></div><p>Selection uses the selection block. Final model and preprocessing are fitted on training plus selection, then frozen before calibration and test.</p></section>
    <section class="panel"><h2>Where does the error collect?</h2><div id="cities"></div></section>
    <section class="panel"><h2>Remove an input. Measure the difference.</h2><div id="ablations"></div></section>
    <section class="panel"><h2>What was available at estimate time?</h2><div id="audit"></div><p id="split"></p><ul id="limits"></ul></section>"""
    script="""
    const chosen=D.models.find(x=>x.model===D.selected);
    cards([['Selected model',D.selected,'Lowest selection MAE'],['Test MAE','$'+N(chosen.test_mae,0),'Source-defined price, CAD'],['Band test coverage',N(D.band_coverage_pct,1)+'%','90% calibration error band'],['Usable records',D.audit.usable_rows,D.source.kind]]);
    document.getElementById('sourceNotice').textContent=D.source.kind==='synthetic_demo'?'Synthetic demonstration data. These scores verify the pipeline, not real Ontario housing accuracy.':'User-supplied data. Confirm target meaning and source permissions before interpreting or sharing.';
    document.getElementById('case').innerHTML=D.cases.map((c,i)=>'<option value="'+i+'">Row '+c.row+' · '+E(c.city)+'</option>').join('');
    function estimate(){const c=D.cases[Number(document.getElementById('case').value)];table('estimate',['Measure','Value'],[['Model estimate','$'+N(c.prediction,0)],['Calibration error band','$'+N(c.lower,0)+' to $'+N(c.upper,0)],['Observed held-out price','$'+N(c.actual,0)],['Training city records',c.training_city_records],['City median / fallback','$'+N(c.city_median_baseline,0)]]);document.getElementById('review').textContent=c.review_reason;document.getElementById('review').className='notice'+(c.review_required?' warning':'');}
    document.getElementById('case').addEventListener('change',estimate);estimate();
    table('models',['Model','Selection MAE, CAD','Test MAE, CAD','Test RMSE, CAD'],D.models.map(r=>[r.model+(r.model===D.selected?' · selected':''),N(r.selection_mae),N(r.test_mae),N(r.test_rmse)]));
    table('cities',['City','Test records','Test MAE, CAD'],D.city_errors.map(r=>[r.city,r.test_rows,N(r.mae)]));
    table('ablations',['Removed input','Test MAE, CAD','Change in MAE, CAD'],D.ablations.map(r=>[r.removed,N(r.test_mae),N(r.change_from_selected_mae)]));
    table('audit',['Boundary','Recorded value'],[['Allowlisted inputs',D.audit.features.join(', ')],['Ignored columns',D.audit.ignored_columns.join(', ')||'None'],['Train / select / calibrate / test',Object.values(D.split_rows).join(' / ')],['Source SHA-256',D.source.sha256]]);
    document.getElementById('split').textContent=D.split_policy;document.getElementById('limits').innerHTML=D.limits.map(x=>'<li>'+E(x)+'</li>').join('');
    """
    write_report(path,"When should a price estimate ask for review?",
                 "An explicit feature boundary, honest baselines and visible uncertainty.",result,body,script)

def run(path,demo=False):
    path=Path(path);raw=pd.read_csv(path);frame,audit=prepare(raw)
    source={"kind":"synthetic_demo" if demo else "user_supplied","file":path.name,
            "sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    result=evaluate(frame,audit,source)
    out=ROOT/"results"/("demo" if demo else "private");out.mkdir(parents=True,exist_ok=True)
    (out/"evidence.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    render(result,ROOT/"report.html" if demo else out/"report.html")
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--data",type=Path);parser.add_argument("--demo",action="store_true")
    args=parser.parse_args()
    if not args.demo and not args.data:parser.error("Provide --data your-file.csv or explicitly choose --demo.")
    result=run(ROOT/"data/demo_housing.csv" if args.demo else args.data,args.demo)
    print(json.dumps({"source":result["source"],"selected":result["selected"],"models":result["models"]},indent=2))
