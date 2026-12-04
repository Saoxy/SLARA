"""Run the primary SLARA comparison and save all raw numerical outputs."""
from pathlib import Path
import sys, json, time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'code'))
from slara_model import *
RES=ROOT/'results'; RES.mkdir(exist_ok=True)

def subset(sc,idx):
    idx=np.asarray(idx,int)
    return Scenarios(sc.demand[idx],sc.availability[idx],sc.hazard[idx],np.full(len(idx),1/len(idx)))

def serial_metrics(ev):
    return {k:float(v) for k,v in ev.items() if np.isscalar(v)}

inst=load_instance(ROOT,k=18)
initial=make_scenarios(inst,18,12026)
pool=make_scenarios(inst,384,22026)
print('Solving adaptive SLARA...',flush=True)
slara,final_sc,history=adaptive_slara(inst,initial,pool,add=6,rounds=3,p=7,time_limit=240)
unique_scenarios={(final_sc.demand[s].tobytes(),final_sc.availability[s].tobytes()) for s in range(len(final_sc.demand))}
assert len(final_sc.demand)==36 and len(unique_scenarios)==36, 'Scenario separation produced duplicate training scenarios.'
assert len(set(slara['selected_scenarios']))==18, 'A pool scenario was selected more than once.'
np.savez_compressed(RES/'training_scenarios.npz',demand=final_sc.demand,availability=final_sc.availability,hazard=final_sc.hazard)
solutions={'SLARA':slara}
for variant in ['DPM','RWPM','SAA','RO','CVaR']:
    sc=make_scenarios(inst,1,12026,nominal=True) if variant in {'DPM','RWPM'} else final_sc
    print('Solving',variant,flush=True)
    solutions[variant]=solve_model(inst,sc,variant=variant,p=7,time_limit=240)
# Independent final stress scenarios, never used in siting or scenario separation.
test=make_scenarios(inst,2000,32026)
np.savez_compressed(RES/'test_scenarios.npz',demand=test.demand,availability=test.availability,hazard=test.hazard)
rows=[]
for name,sol in solutions.items():
    ev=evaluate(inst,sol,test)
    row={'method':name,**serial_metrics(ev),'objective':sol['objective'],'solution_time_s':sol['time'],
         'mip_gap':sol['mip_gap'],'variables':sol['variables'],'constraints':sol['constraints']}
    # Percentile bootstrap over out-of-sample scenarios.
    rng=np.random.default_rng(925); short=ev['scenario_shortage']
    bf=[]; bc=[]
    for b in range(500):
        idx=rng.integers(0,len(test.demand),len(test.demand))
        # Use the same pooled-demand definition as the reported fill rate.
        bf.append(1-ev['unmet'][idx].sum()/test.demand[idx].sum())
        ss=np.sort(short[idx]); bc.append(ss[int(np.ceil(.95*len(ss)))-1:].mean())
    row['fill_ci_low'],row['fill_ci_high']=np.quantile(bf,[.025,.975])
    row['cvar_ci_low'],row['cvar_ci_high']=np.quantile(bc,[.025,.975])
    rows.append(row)
    np.savez_compressed(RES/f'solution_{name}.npz',y=sol['y'],x=sol['x'],county_fill=ev['county_fill'],
                        scenario_shortage=ev['scenario_shortage'],unmet=ev['unmet'],delivered=ev['delivered'])
    pd.DataFrame({'fips':inst.df.fips,'county':inst.df.county,'opened':sol['y'],
                  'county_fill_rate':ev['county_fill']}).to_csv(RES/f'county_service_{name}.csv',index=False)
    print(name,{k:round(v,5) for k,v in row.items() if isinstance(v,float)},flush=True)
pd.DataFrame(rows).to_csv(RES/'main_comparison.csv',index=False)
pd.DataFrame(history).to_csv(RES/'adaptive_history.csv',index=False)
# Save allocation matrices in a readable long format.
for name,sol in solutions.items():
    rr=[]
    for a,(i,j) in enumerate(inst.arcs):
        if sol['x'][a]>1e-7:
            rr.append({'facility_fips':inst.df.fips.iloc[i],'facility':inst.df.county.iloc[i],
                       'county_fips':inst.df.fips.iloc[j],'county':inst.df.county.iloc[j],
                       'fraction':sol['x'][a],'distance_km':inst.distance[i,j]})
    pd.DataFrame(rr).to_csv(RES/f'allocation_{name}.csv',index=False)
meta={'planning_seed':12026,'separation_seed':22026,'test_seed':32026,'test_scenarios':2000,
      'initial_scenarios':18,'separation_pool':384,'scenarios_added_per_round':6,'rounds':3,
      'final_training_scenarios':len(final_sc.demand),'unique_training_scenarios':len(unique_scenarios),
      'facilities':7,'nearest_candidates':18,
      'cvar_alpha':.95,'bootstrap_replications':500,'main_time_limit_s':240,
      'additional_time_limit_s':120,'mip_relative_gap_tolerance':1e-5,'methods':list(solutions)}
(RES/'experiment_metadata.json').write_text(json.dumps(meta,indent=2))
print('MAIN EXPERIMENT COMPLETE',flush=True)
