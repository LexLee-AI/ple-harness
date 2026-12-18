import json, glob, csv, os

import sys
RUNS_DIR = sys.argv[1] if len(sys.argv) > 1 else '../runs'
RUNS = ['les1','les2','foot1','foot2','fire1']
TASK = {'les1':'les-mesh-resolution','les2':'les-mesh-resolution','foot1':'footing-settlement-verification','foot2':'footing-settlement-verification','fire1':'fire-test-validation-memo'}
HARNESS = {'les1':'v3.1 (61108f3)','les2':'v3.2.2 (fba8a43)','foot1':'v3.2 (fad1e3e)','foot2':'v3.2.2 (fba8a43)','fire1':'v3.2 (fad1e3e)'}

# classification per (run,index) for FAILED criteria only
CLS = {
 'les1': {0:'a',1:'a',3:'d',5:'b',7:'b',8:'d',9:'c',12:'c',13:'a'},
 'les2': {0:'a',1:'f',3:'d',4:'e',5:'b',7:'b',8:'e',9:'c',11:'e',12:'c'},
 'foot1': {0:'b',1:'b',2:'b',3:'b',4:'b',5:'b',6:'f',7:'d',8:'c',12:'d',13:'d',14:'d'},
 'foot2': {0:'b',1:'b',2:'b',3:'b',4:'b',5:'b',7:'c',8:'c'},
 'fire1': {i:'c' for i in [0,1,2,3,4,6,7,8,9,10,12,13,14,15,16,19,21,23,24,25,26,28,29,31,34,35,37,38,39,40,41,42,43,44,45]},
}

rows=[]; summ={}
for run in RUNS:
    gf=glob.glob(f'{RUNS_DIR}/{run}/ple-logs-*/ple/runs/*/attempt1/jobs/dev/*/verifier/grade.json')[0]
    gd=json.load(open(gf))
    # rubric text
    vdir=os.path.dirname(gf)
    cand=[f for f in glob.glob(vdir+'/*.json') if 'grade' not in os.path.basename(f) and 'reward' not in os.path.basename(f)]
    crit={}
    if cand:
        d=json.load(open(cand[0]))
        if d.get('rubrics'):
            for i,r in enumerate(d['rubrics']):
                crit[i]=r.get('name','')
        elif d.get('verifiers'):
            for i,r in enumerate(d['verifiers']):
                crit[i]=r['config_input']['criteria']
    for g in gd['grades']:
        i=g['index']; w=g['weight']; passed=bool(g['passed'])
        c=CLS[run].get(i) if not passed else ''
        rows.append(dict(run=run, task=TASK[run], harness=HARNESS[run], index=i, weight=w,
                         passed=int(passed), category=c or '', criterion=crit.get(i,'')[:400],
                         reason_excerpt=str(g.get('reason','')).replace('\n',' ')[:400]))
    fails=[g for g in gd['grades'] if not g['passed']]
    cat_w={}; cat_n={}
    for g in fails:
        c=CLS[run][g['index']]
        cat_w[c]=cat_w.get(c,0)+g['weight']; cat_n[c]=cat_n.get(c,0)+1
    summ[run]=dict(task=TASK[run], harness=HARNESS[run], score=round(gd['score'],6),
        n=len(gd['grades']), n_pass=sum(1 for g in gd['grades'] if g['passed']),
        w_pass=sum(g['weight'] for g in gd['grades'] if g['passed']),
        w_total=sum(g['weight'] for g in gd['grades']),
        n_fail=len(fails), w_fail=sum(g['weight'] for g in fails),
        by_category_w=cat_w, by_category_n=cat_n)

out=os.path.dirname(os.path.abspath(__file__))
with open(out+'/criteria_breakdown.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f, fieldnames=['run','task','harness','index','weight','passed','category','criterion','reason_excerpt'])
    w.writeheader(); w.writerows(rows)
json.dump(summ, open(out+'/summary_stats.json','w'), indent=1, ensure_ascii=False)
# verify sums
for r,s in summ.items():
    assert s['w_pass']+s['w_fail']==s['w_total'], (r,s)
    assert sum(s['by_category_w'].values())==s['w_fail'], (r, s['by_category_w'], s['w_fail'])
print(json.dumps(summ, indent=1, ensure_ascii=False))
tot={}
for s in summ.values():
    for k,v in s['by_category_w'].items(): tot[k]=tot.get(k,0)+v
print('TOTAL by cat weight:', tot, 'sum', sum(tot.values()))
