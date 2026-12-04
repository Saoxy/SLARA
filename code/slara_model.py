"""SLARA: Security--Logistics Adaptive Robust Allocation.

A sparse mixed-integer linear formulation and reproducible scenario evaluator.
Only facility siting and allocation are optimized; recourse delivery is evaluated
with a proportional, capacity-feasible rule that is optimal for total shortage.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import time
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix

@dataclass
class Instance:
    df: pd.DataFrame
    distance: np.ndarray
    arcs: list
    neighbours: list
    D: np.ndarray
    U: np.ndarray
    fixed: np.ndarray
    total_D: float

@dataclass
class Scenarios:
    demand: np.ndarray       # S x J
    availability: np.ndarray # S x I
    hazard: np.ndarray       # S
    probabilities: np.ndarray

class SparseBuilder:
    def __init__(self, n):
        self.n=n; self.rows=[]; self.cols=[]; self.vals=[]; self.lb=[]; self.ub=[]; self.c=np.zeros(n)
    def add(self, terms, lb=-np.inf, ub=np.inf):
        r=len(self.lb)
        for col,val in terms:
            if abs(val)>1e-14:
                self.rows.append(r); self.cols.append(col); self.vals.append(val)
        self.lb.append(lb); self.ub.append(ub)
    def finish(self):
        A=coo_matrix((self.vals,(self.rows,self.cols)),shape=(len(self.lb),self.n)).tocsr()
        return A,np.array(self.lb),np.array(self.ub)

def load_instance(root: Path, k=18):
    df=pd.read_csv(root/"data/processed/florida_planning_counties.csv")
    dist=pd.read_csv(root/"data/processed/county_distance_km.csv",index_col=0).to_numpy()
    n=len(df); neighbours=[]; arcs=[]
    for j in range(n):
        near=list(np.argsort(dist[:,j])[:k])
        neighbours.append(near)
        for i in near: arcs.append((i,j))
    D=df.planning_demand.to_numpy(float)
    U=df.planning_capacity.to_numpy(float)
    fixed=df.planning_fixed_cost.to_numpy(float)
    return Instance(df,dist,arcs,neighbours,D,U,fixed,D.sum())

def make_scenarios(inst: Instance, n, seed, nominal=False):
    rng=np.random.default_rng(seed); m=len(inst.df)
    hazards=["HRCN","IFLD","TRND","WFIR"]
    H=np.column_stack([inst.df[f"{h}_RISKS"].to_numpy(float) for h in hazards])
    eal=np.array([inst.df[f"{h}_EALT"].sum() for h in hazards],float)
    if nominal:
        return Scenarios(inst.D[None,:].copy(),np.ones((1,m)),np.array([-1]),np.array([1.0]))
    # Spatially correlated log-demand errors; fixed by distance and seed.
    L=180.0; sigma=.12
    corr=np.exp(-(inst.distance/L)**2/2)
    corr+=1e-8*np.eye(m)
    chol=np.linalg.cholesky(corr)
    hs=rng.choice(len(hazards),size=n,p=eal/eal.sum())
    noise=(chol@rng.normal(size=(m,n))).T*sigma
    intensity=.55+.45*H[np.arange(m)[None,:],hs[:,None]]/100
    demand=inst.D[None,:]*intensity*np.exp(noise-.5*sigma**2)
    shock=rng.uniform(.6,1.4,size=(n,1))
    availability=1-.25*(H[np.arange(m)[None,:],hs[:,None]]/100)*shock+rng.normal(0,.035,size=(n,m))
    availability=np.clip(availability,.25,1.0)
    return Scenarios(demand,availability,hs,np.full(n,1/n))

def solve_model(inst: Instance, sc: Scenarios, variant="SLARA", p=7,
                equity_weight=1.0, tail_weight=2.0, time_limit=180):
    """Solve one model variant.

    Variants: DPM, RWPM, SAA, RO, CVaR, SLARA, NoEquity, NoRedundancy.
    DPM differs by using population-proportional nominal allocation weights.
    """
    start=time.perf_counter(); n=len(inst.df); A=len(inst.arcs); S=len(sc.demand)
    is_nominal=variant in {"DPM","RWPM"}
    use_tail=variant in {"RO","CVaR","SLARA","NoEquity","NoRedundancy","NoRisk"}
    use_equity=variant in {"SLARA","NoRedundancy","NoTail","NoRisk"}
    use_redundancy=variant in {"SLARA","NoEquity","NoTail","NoRisk"}
    # Variable blocks.
    y=np.arange(n); x=n+np.arange(A); off=n+A
    r=off+np.arange(S*A); off+=S*A
    u=off+np.arange(S*n); off+=S*n
    eta=off; off+=1
    z=off+np.arange(S) if (use_tail and variant!="RO") else np.array([],int)
    off+=len(z)
    e=off+np.arange(n) if use_equity else np.array([],int); off+=len(e)
    nv=off; b=SparseBuilder(nv)
    integrality=np.zeros(nv,int); integrality[y]=1
    lower=np.zeros(nv); upper=np.full(nv,np.inf); upper[y]=1; upper[x]=1
    # Objective: all operational terms are dimensionless.
    b.c[y]=.03*inst.fixed
    alloc_D=(inst.df.population.to_numpy(float)/1000) if variant in {"DPM","NoRisk"} else inst.D
    for a,(i,j) in enumerate(inst.arcs):
        b.c[x[a]]=.50*(alloc_D[j]/alloc_D.sum())*(inst.distance[i,j]/200)
    for s in range(S):
        b.c[u[s*n:(s+1)*n]]=3.0*sc.probabilities[s]/inst.total_D
    if use_tail:
        if variant=="RO": b.c[eta]=tail_weight
        else:
            alpha=.95
            b.c[eta]=tail_weight
            b.c[z]=tail_weight*sc.probabilities/(1-alpha)
    if use_equity:
        w=inst.df.social_vulnerability.to_numpy(float)+10
        b.c[e]=equity_weight*w/w.sum()
    b.add([(int(y[i]),1) for i in range(n)],lb=p,ub=p)
    arc_by_j=[[a for a,(i,jj) in enumerate(inst.arcs) if jj==j] for j in range(n)]
    arc_by_i=[[a for a,(ii,j) in enumerate(inst.arcs) if ii==i] for i in range(n)]
    for j in range(n):
        b.add([(int(x[a]),1) for a in arc_by_j[j]],lb=1,ub=1)
    for a,(i,j) in enumerate(inst.arcs):
        b.add([(int(x[a]),1),(int(y[i]),-1)],ub=0)
    # Demand, capacity and fixed-allocation recourse constraints.
    for s in range(S):
        for j in range(n):
            terms=[(int(r[s*A+a]),1) for a in arc_by_j[j]]+[(int(u[s*n+j]),1)]
            b.add(terms,lb=sc.demand[s,j],ub=sc.demand[s,j])
        for i in range(n):
            terms=[(int(r[s*A+a]),1) for a in arc_by_i[i]]+[(int(y[i]),-inst.U[i]*sc.availability[s,i])]
            b.add(terms,ub=0)
        for a,(i,j) in enumerate(inst.arcs):
            b.add([(int(r[s*A+a]),1),(int(x[a]),-sc.demand[s,j])],ub=0)
        short=[(int(u[s*n+j]),1/inst.total_D) for j in range(n)]
        if use_tail and variant=="RO":
            b.add(short+[(int(eta),-1)],ub=0)
        elif use_tail:
            b.add([(int(z[s]),1),(int(eta),1)]+[(col,-val) for col,val in short],lb=0)
    if use_equity:
        for j in range(n):
            qj=[(int(u[s*n+j]),sc.probabilities[s]/inst.D[j]) for s in range(S)]
            qb=[(int(u[s*n+jj]),sc.probabilities[s]/inst.total_D) for s in range(S) for jj in range(n)]
            b.add([(int(e[j]),1)]+[(col,-val) for col,val in qj]+qb,lb=0)
            b.add([(int(e[j]),1)]+qj+[(col,-val) for col,val in qb],lb=0)
    # Two nearby facilities for the highest-risk tercile in SLARA only.
    if use_redundancy:
        threshold=inst.df.risk_score.quantile(2/3)
        for j in range(n):
            if inst.df.risk_score.iloc[j]>=threshold:
                b.add([(int(y[i]),1) for i in inst.neighbours[j]],lb=2)
    Amat,clb,cub=b.finish()
    res=milp(c=b.c,integrality=integrality,bounds=Bounds(lower,upper),
             constraints=LinearConstraint(Amat,clb,cub),
             options={"time_limit":time_limit,"mip_rel_gap":1e-5,"presolve":True})
    if res.x is None:
        raise RuntimeError(f"{variant} failed: {res.message}")
    sol={"variant":variant,"p":p,"y":(res.x[y]>.5).astype(int),"x":np.maximum(res.x[x],0),
         "objective":float(res.fun),"time":time.perf_counter()-start,"solver_status":res.message,
         "mip_gap":float(getattr(res,"mip_gap",np.nan)),"variables":nv,"constraints":Amat.shape[0],
         "equity_weight":equity_weight,"tail_weight":tail_weight,"scenario_count":S}
    return sol

def evaluate(inst: Instance, sol, sc: Scenarios):
    """Evaluate out-of-sample recourse and service equity without new optimization."""
    y=sol["y"]; x=sol["x"]; n=len(inst.df); S=len(sc.demand)
    X=np.zeros((n,n))
    for a,(i,j) in enumerate(inst.arcs): X[i,j]=x[a]
    unmet=np.zeros((S,n)); delivered=np.zeros((S,n))
    for s in range(S):
        assigned=X*sc.demand[s][None,:]
        load=assigned.sum(axis=1)
        cap=inst.U*y*sc.availability[s]
        ratio=np.minimum(1,np.divide(cap,load,out=np.zeros(n),where=load>1e-12))
        R=assigned*ratio[:,None]
        delivered[s]=R.sum(axis=0)
        unmet[s]=np.maximum(sc.demand[s]-delivered[s],0)
    total_short=unmet.sum(axis=1)/inst.total_D
    alpha=.95; sorted_short=np.sort(total_short)
    k=int(np.ceil(alpha*S))-1
    cvar=sorted_short[k:].mean()
    county_fill=1-unmet.mean(axis=0)/sc.demand.mean(axis=0)
    county_fill=np.clip(county_fill,0,1)
    # Population-weighted Gini coefficient of county fill rates.
    order=np.argsort(county_fill); f=county_fill[order]
    w=inst.df.population.to_numpy(float)[order]; w=w/w.sum()
    cw=np.cumsum(w); gini=1-np.sum(w*(2*np.cumsum(w*f)-w*f))/(np.sum(w)*np.sum(w*f)) if np.sum(w*f)>0 else 1
    # Equivalent weighted pairwise formula is more stable and direct.
    gini=np.sum(w[:,None]*w[None,:]*np.abs(f[:,None]-f[None,:]))/(2*np.sum(w*f))
    sovi=inst.df.social_vulnerability.to_numpy(); high=sovi>=np.quantile(sovi,2/3); low=sovi<=np.quantile(sovi,1/3)
    coverage=[]
    threshold=inst.df.risk_score.quantile(2/3)
    for j in range(n):
        if inst.df.risk_score.iloc[j]>=threshold:
            coverage.append(sum(y[inst.neighbours[j]])>=2)
    return {
        "fill_rate":1-unmet.sum()/sc.demand.sum(),
        "mean_shortage":total_short.mean(),
        "cvar95_shortage":cvar,
        "p05_fill":np.quantile(1-unmet.sum(axis=1)/sc.demand.sum(axis=1),.05),
        "worst_fill":np.min(1-unmet.sum(axis=1)/sc.demand.sum(axis=1)),
        "fill_gini":gini,
        "vulnerable_fill_gap":county_fill[high].mean()-county_fill[low].mean(),
        "high_risk_redundancy":np.mean(coverage),
        "opened":int(y.sum()),
        "travel_index":sum(inst.D[j]/inst.total_D*inst.distance[i,j]/200*x[a] for a,(i,j) in enumerate(inst.arcs)),
        "county_fill":county_fill,
        "scenario_shortage":total_short,
        "unmet":unmet,
        "delivered":delivered
    }

def adaptive_slara(inst, initial, pool, add=8, rounds=3, **kwargs):
    """Violation-guided scenario separation using a pool disjoint from final tests."""
    selected=[]  # Pool indices already appended; they cannot be selected again.
    current=initial; total_time=0; history=[]
    sol=None
    for iteration in range(rounds):
        sol=solve_model(inst,current,variant="SLARA",**kwargs)
        total_time+=sol["time"]
        evaluated=evaluate(inst,sol,pool)
        history.append({"iteration":iteration+1,"scenarios":len(current.demand),
                        "pool_cvar95":evaluated["cvar95_shortage"],
                        "pool_fill":evaluated["fill_rate"],"time":sol["time"]})
        ranked=np.argsort(evaluated["scenario_shortage"])[::-1]
        new=[int(i) for i in ranked if int(i) not in selected][:add]
        if len(new)<add:
            raise RuntimeError("Separation pool is exhausted before the requested augmentation.")
        selected.extend(new)
        # Append the most violating previously unselected scenarios.
        current=Scenarios(np.vstack([current.demand,pool.demand[new]]),
                          np.vstack([current.availability,pool.availability[new]]),
                          np.concatenate([current.hazard,pool.hazard[new]]),None)
        current.probabilities=np.full(len(current.demand),1/len(current.demand))
    # The loop above separates scenarios after each intermediate solve.  Solve
    # once more on the final enriched set so that the returned first-stage
    # decision and the archived training scenarios are exactly aligned.
    sol=solve_model(inst,current,variant="SLARA",**kwargs)
    total_time+=sol["time"]
    evaluated=evaluate(inst,sol,pool)
    history.append({"iteration":rounds+1,"scenarios":len(current.demand),
                    "pool_cvar95":evaluated["cvar95_shortage"],
                    "pool_fill":evaluated["fill_rate"],"time":sol["time"]})
    sol["time"]=total_time; sol["adaptive_history"]=history
    sol["selected_scenarios"]=selected
    return sol,current,history
