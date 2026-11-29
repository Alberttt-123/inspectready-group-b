"""Retrospective inspection prioritization, never a food safety determination."""
import re
import numpy as np
import pandas as pd

REQUIRED = {'inspection_id','license_','inspection_date','facility_type','inspection_type','risk','zip','results','violations'}
OUTCOMES = {'Pass', 'Pass w/ Conditions', 'Fail'}

def validate(df):
    missing = sorted(REQUIRED - set(df.columns))
    if missing:
        raise ValueError('Missing columns: ' + ', '.join(missing))
    if len(df) > 50000 or len(df) < 100:
        raise ValueError('Upload between 100 and 50000 inspection records.')
    df = df.copy().fillna('')
    dates = pd.to_datetime(df.inspection_date, errors='coerce')
    mask = dates.notna() & df.results.isin(OUTCOMES) & df.facility_type.eq('Restaurant') & df.inspection_type.eq('Canvass')
    cleaned = df.loc[mask].drop_duplicates('inspection_id').copy()
    cleaned['inspection_date'] = dates.loc[cleaned.index].dt.strftime('%Y-%m-%d')
    if len(cleaned) < 100:
        raise ValueError('Fewer than 100 usable Restaurant / Canvass records with valid outcomes.')
    if (cleaned.inspection_id == '').any():
        raise ValueError('Inspection IDs must be nonempty.')
    return cleaned, {'input_rows':len(df),'usable_rows':len(cleaned),'excluded_or_duplicate_rows':len(df)-len(cleaned)}

def analyze(rows, budget_percent=20):
    from sklearn.compose import ColumnTransformer
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix
    df, quality = validate(pd.DataFrame(rows))
    df = df.sort_values(['inspection_date','inspection_id']).reset_index(drop=True)
    df['fail'] = df.results.eq('Fail').astype(int)
    df['year'] = df.inspection_date.str[:4].astype(int)
    df['month'] = df.inspection_date.str[5:7]
    # History only uses strictly earlier dates. No current result/violations enters X.
    history = {}; counts=[]; rates=[]
    for date, batch in df.groupby('inspection_date', sort=True):
        for i, row in batch.iterrows():
            key = row.license_
            n, f = history.get(key,(0,0)) if key and key != '0' else (0,0)
            counts.append((i,n)); rates.append((i,f/n if n else 0))
        for _, row in batch.iterrows():
            if row.license_ and row.license_ != '0':
                n,f=history.get(row.license_,(0,0)); history[row.license_]=(n+1,f+int(row.fail))
    df['prior_count'] = pd.Series(dict(counts)); df['prior_fail_rate'] = pd.Series(dict(rates))
    train = df[df.year == 2023]; val = df[df.year == 2024]; test = df[df.year == 2025].copy()
    for name, part in [('2023 training',train),('2024 validation',val),('2025 test',test)]:
        if len(part)<30 or part.fail.nunique()!=2:
            raise ValueError(name+' requires >=30 records and both Fail and non-Fail outcomes.')
    cats=['risk','zip','month']; nums=['prior_count','prior_fail_rate']
    prep=ColumnTransformer([('category',OneHotEncoder(handle_unknown='ignore'),cats),('numeric',StandardScaler(),nums)])
    model=Pipeline([('features',prep),('classifier',LogisticRegression(max_iter=1000,random_state=42))])
    model.fit(train[cats+nums],train.fail)
    vp=model.predict_proba(val[cats+nums])[:,1]
    candidates=[.2,.3,.4,.5,.6]
    threshold=max(candidates,key=lambda t:f1_score(val.fail,vp>=t,zero_division=0))
    p=model.predict_proba(test[cats+nums])[:,1]; pred=p>=threshold; y=test.fail.to_numpy()
    n=max(1,int(np.ceil(len(test)*budget_percent/100)))
    ranked=np.argsort(-p,kind='stable')
    # Fixed simple comparator: official risk category; deterministic date/ID tie break.
    risk=test.risk.str.extract(r'([123])',expand=False).fillna('4').astype(int).to_numpy()
    base=np.argsort(risk,kind='stable')
    capture=lambda ix: float(y[ix[:n]].sum()/y.sum())
    metrics={'threshold_selected_on_2024':threshold,'precision':float(precision_score(y,pred,zero_division=0)),'recall':float(recall_score(y,pred,zero_division=0)),'f1':float(f1_score(y,pred,zero_division=0)),'roc_auc':float(roc_auc_score(y,p)),'average_precision':float(average_precision_score(y,p)),'test_fail_prevalence':float(y.mean()),'confusion_matrix_tn_fp_fn_tp':confusion_matrix(y,pred,labels=[0,1]).ravel().tolist(),'budget_percent':budget_percent,'budget_records':n,'model_fail_capture':capture(ranked),'risk_baseline_fail_capture':capture(base),'random_expected_fail_capture':n/len(test),'train_rows':len(train),'validation_rows':len(val),'test_rows':len(test)}
    monthly=df.groupby(df.inspection_date.str[:7]).agg(inspections=('fail','size'),failures=('fail','sum')).reset_index().rename(columns={'inspection_date':'month'}).to_dict('records')
    codes={}; descriptions={}
    for text in df.violations:
        for code, description in re.findall(r'(?:^|\|)\s*(\d+)\.\s*(.*?)(?=\s*-\s*Comments:|\||$)',str(text)):
            descriptions.setdefault(code,description.strip()[:200])
        # Count inspections mentioning each code, not keyword frequency.
        for code in set(re.findall(r'(?:^|\|)\s*(\d+)\.',str(text))):
            codes[code]=codes.get(code,0)+1
    violations=[{'code':k,'description':descriptions.get(k,''),'inspections':v} for k,v in sorted(codes.items(),key=lambda x:-x[1])[:10]]
    ranking=[]
    for idx in ranked[:min(n,100)]:
        row=test.iloc[idx]
        ranking.append({'inspection_id':row.inspection_id,'license':row.license_,'date':row.inspection_date,'risk':row.risk,'probability':round(float(p[idx]),4),'observed_result':row.results,'prior_count':int(row.prior_count),'prior_fail_rate':round(float(row.prior_fail_rate),4)})
    misses=test.loc[(y==1)&(~pred)]
    limitation='Chronological retrospective evaluation of inspected restaurants only; inspection selection bias, incomplete pre-2023 history, geographic transfer limits and a single-node deployment remain. Probabilities are uncalibrated. Ranking counts inspection events, not unique stores. Prior outcomes become available after each historical date; actual publication delays are not modeled. This is not a food-safety determination.'
    findings=f"The uploaded data contains {len(df)} usable inspections. On {len(test)} held-out 2025 inspections, selecting {budget_percent}% of inspection events captures {metrics['model_fail_capture']:.1%} of failures; the official-risk comparator captures {metrics['risk_baseline_fail_capture']:.1%}. ROC AUC is {metrics['roc_auc']:.3f}. These are retrospective results, not evidence of causal business improvement."
    return {'quality':quality,'metrics':metrics,'monthly':monthly,'violations':violations,'ranking':ranking,'failure_example':None if misses.empty else {'inspection_id':misses.iloc[0].inspection_id,'observed_result':'Fail','explanation':'Model predicted below threshold despite observed failure.'},'report':{'findings':findings,'business_meaning':'Use ranking as one input to schedule internal preparation; use observed violation-code counts to focus staff review. Compare captured failures at the same review budget before choosing a prioritization policy. An operator must interpret code descriptions in the official documentation.','limitations':limitation,'method':'2023 train / 2024 threshold validation / 2025 test. Logistic regression using risk, ZIP, month and strictly prior-date inspection history. Current results and violation text are excluded from predictors.'}}
