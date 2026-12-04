"""Ablation, parameter, budget, sample-size and disruption-stress experiments."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'code'))
from slara_model import *
RES=ROOT/'results'
inst=load_instance(ROOT,k=18)
tr=np.load(RES/'training_scenarios.npz');te=np.load(RES/'test_scenarios.npz')
train=Scenarios(tr['demand'],tr['availability'],tr['hazard'],np.full(len(tr['demand']),1/len(tr['demand'])))
test=Scenarios(te['demand'],te['availability'],te['hazard'],np.full(len(te['demand']),1/len(te['demand'])))
def subset(sc,n):return Scenarios(sc.demand[:n],sc.availability[:n],sc.hazard[:n],np.full(n,1/n))
def row(name,sol,ev,extra=None):
    d={'method':name,**{k:float(v) for k,v in ev.items() if np.isscalar(v)},
       'objective':sol['objective'],'solution_time_s':sol['time'],'mip_gap':sol['mip_gap'],
       'variables':sol['variables'],'constraints':sol['constraints']}
    if extra:d.update(extra)
    return d
# Ablation: remove one SLARA component at a time; NoSeparation uses only initial scenarios.
rows=[]
for variant in ['NoTail','NoEquity','NoRedundancy','NoRisk']:
    print('Ablation',variant,flush=True)
    sol=solve_model(inst,train,variant=variant,p=7,time_limit=120)
    ev=evaluate(inst,sol,test);rows.append(row(variant,sol,ev))
    np.savez_compressed(RES/f'solution_{variant}.npz',y=sol['y'],x=sol['x'],county_fill=ev['county_fill'],scenario_shortage=ev['scenario_shortage'])
print('Ablation NoSeparation',flush=True)
sol=solve_model(inst,subset(train,18),variant='SLARA',p=7,time_limit=120)
ev=evaluate(inst,sol,test);rows.append(row('NoSeparation',sol,ev,{'scenario_count':18}))
np.savez_compressed(RES/'solution_NoSeparation.npz',y=sol['y'],x=sol['x'],county_fill=ev['county_fill'],scenario_shortage=ev['scenario_shortage'])
pd.DataFrame(rows).to_csv(RES/'ablation_results.csv',index=False)
# Joint tail-risk and equity sensitivity on a common 24-scenario design.
rows=[];sc24=subset(train,24)
for tail in [.5,2.,4.]:
    for equity in [0.,1.,3.]:
        print('Sensitivity',tail,equity,flush=True)
        sol=solve_model(inst,sc24,variant='SLARA',p=7,tail_weight=tail,equity_weight=equity,time_limit=120)
        ev=evaluate(inst,sol,test)
        rows.append(row('SLARA',sol,ev,{'tail_weight':tail,'equity_weight':equity,'scenario_count':24}))
pd.DataFrame(rows).to_csv(RES/'sensitivity_results.csv',index=False)
# Facility-budget and scenario-sample-size robustness.
rows=[]
for p in [6,7,8]:
    for variant in ['DPM','SAA','CVaR','SLARA']:
        print('Budget',p,variant,flush=True)
        sc=make_scenarios(inst,1,12026,nominal=True) if variant=='DPM' else sc24
        sol=solve_model(inst,sc,variant=variant,p=p,time_limit=120)
        ev=evaluate(inst,sol,test);rows.append(row(variant,sol,ev,{'p':p,'scenario_count':len(sc.demand)}))
pd.DataFrame(rows).to_csv(RES/'budget_results.csv',index=False)
rows=[]
for ns in [12,24,36]:
    print('Sample size',ns,flush=True)
    sol=solve_model(inst,subset(train,ns),variant='SLARA',p=7,time_limit=120)
    ev=evaluate(inst,sol,test);rows.append(row('SLARA',sol,ev,{'scenario_count':ns}))
pd.DataFrame(rows).to_csv(RES/'sample_size_results.csv',index=False)
# Stress multipliers alter only evaluation, never the optimized first-stage decisions.
rows=[]
for name in ['DPM','RWPM','SAA','RO','CVaR','SLARA']:
    z=np.load(RES/f'solution_{name}.npz');sol={'y':z['y'],'x':z['x']}
    for gamma in [.6,.8,1.,1.2,1.4]:
        sc=Scenarios(test.demand[:1000]*(.7+.3*gamma),
                     np.clip(test.availability[:1000]/gamma,.15,1),
                     test.hazard[:1000],np.full(1000,.001))
        ev=evaluate(inst,sol,sc)
        rows.append({'method':name,'stress_multiplier':gamma,
                     'fill_rate':ev['fill_rate'],'cvar95_shortage':ev['cvar95_shortage'],
                     'p05_fill':ev['p05_fill'],'fill_gini':ev['fill_gini']})
pd.DataFrame(rows).to_csv(RES/'stress_response.csv',index=False)
print('ADDITIONAL EXPERIMENTS COMPLETE',flush=True)
