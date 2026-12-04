"""Fast regression test: separation must never select a pool scenario twice."""
from pathlib import Path
from unittest.mock import patch
import numpy as np
from slara_model import load_instance,make_scenarios,adaptive_slara
ROOT=Path(__file__).resolve().parents[1]
inst=load_instance(ROOT,k=18);n=len(inst.df)
y=np.ones(n,int)  # Dummy evaluator only; no facility-budget assertion here.
x=np.zeros(len(inst.arcs))
for j in range(n):
    a=next(a for a,(i,jj) in enumerate(inst.arcs) if jj==j)
    x[a]=1
def fake_solve(inst,current,variant='SLARA',**kwargs):
    return {'y':y,'x':x,'time':0.0}
initial=make_scenarios(inst,2,101);pool=make_scenarios(inst,12,202)
with patch('slara_model.solve_model',fake_solve):
    sol,final,hist=adaptive_slara(inst,initial,pool,add=2,rounds=2,p=7)
assert len(sol['selected_scenarios'])==4
assert len(set(sol['selected_scenarios']))==4
assert len(final.demand)==6
unique={(final.demand[s].tobytes(),final.availability[s].tobytes()) for s in range(6)}
assert len(unique)==6
assert len(hist)==3 and hist[-1]['scenarios']==6
print('PASS: unique separation, final enriched solve, and six unique scenarios.')
