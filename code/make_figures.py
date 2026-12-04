"""Generate all article figures from archived data and raw experiment outputs.
No bar, column, or pie charts are used. Every figure has PDF and PNG versions.
"""
from pathlib import Path
import json
import numpy as np,pandas as pd,geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib import patches,colors
from matplotlib.path import Path as MplPath
from scipy.interpolate import griddata
ROOT=Path(__file__).resolve().parents[1];RES=ROOT/'results';OUT=ROOT/'figures';OUT.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.titlesize':10,'axes.labelsize':9,'legend.fontsize':8,
                     'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,
                     'ps.fonttype':42,'savefig.bbox':'tight','savefig.pad_inches':.04})
C={'DPM':'#666666','RWPM':'#999999','SAA':'#0072B2','RO':'#D55E00','CVaR':'#CC79A7','SLARA':'#009E73',
   'NoTail':'#56B4E9','NoEquity':'#E69F00','NoRedundancy':'#F0E442','NoRisk':'#CC79A7','NoSeparation':'#000000'}
METHODS=['DPM','RWPM','SAA','RO','CVaR','SLARA']
def save(fig,name):
    fig.savefig(OUT/f'{name}.pdf');fig.savefig(OUT/f'{name}.png',dpi=450);plt.close(fig)
def clean(ax):ax.grid(True,alpha=.16,lw=.6);ax.set_axisbelow(True)
# Figure 1: algorithm framework
fig,ax=plt.subplots(figsize=(12,6.7));ax.set_xlim(0,12);ax.set_ylim(0,7);ax.axis('off')
def box(x,y,w,h,title,body,fc,ec='#264653'):
    p=patches.FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.025,rounding_size=.08',fc=fc,ec=ec,lw=1.1)
    ax.add_patch(p);ax.text(x+.15,y+h-.28,title,fontsize=10,fontweight='bold',va='top')
    ax.text(x+.15,y+h-.65,body,fontsize=8.3,va='top',linespacing=1.45)
def arrow(x1,y1,x2,y2,style='-|>',color='#264653',rad=0):
    ax.add_patch(patches.FancyArrowPatch((x1,y1),(x2,y2),arrowstyle=style,mutation_scale=13,lw=1.2,color=color,connectionstyle=f'arc3,rad={rad}'))
box(.3,4.25,2.55,2.15,'1  Authentic evidence','FEMA NRI, December 2025\n67 Florida counties\nPopulation and expected loss\nVulnerability and resilience','#E8F3F8')
box(3.25,4.25,2.55,2.15,'2  Risk transfer','Risk-adjusted demand $D_j$\nHazard-conditioned $d_{sj}$\nSupply availability $a_{si}$\nSparse candidate arcs','#E9F5DB')
box(6.2,4.25,2.55,2.15,'3  SLARA--MILP','Facility locations $y_i$\nAllocations $x_{ij}$\nMean + CVaR + equity\nTargeted two-facility cover','#FFF2CC')
box(9.15,4.25,2.55,2.15,'4  Frozen evaluation','2,000 independent scenarios\nFill and tail shortage\nGini and vulnerability gap\nCost and solver diagnostics','#FCE4EC')
for x in [2.85,5.8,8.75]:arrow(x,5.33,x+.38,5.33)
box(3.2,1.25,5.65,1.85,'Violation-guided scenario separation','Separate on 18, 24, then 30 scenarios\nScore 384 disjoint pool scenarios by realized shortage\nAdd six per round; final solve uses all 36 scenarios','#EDE7F6')
arrow(7.48,4.22,7.1,3.15,color='#6A51A3')
arrow(6.1,3.12,6.6,4.2,color='#6A51A3',rad=-.25)
ax.text(6.02,.55,'Calibration and separation never access the final stress sample',ha='center',fontsize=9,color='#6A51A3',fontweight='bold')
save(fig,'figure_01_framework')
# Figure 2: authentic risk atlas
gdf=gpd.read_file(ROOT/'data/raw/fema_nri_florida.geojson')
fields=[('HRCN_RISKS','Hurricane risk'),('IFLD_RISKS','Inland flooding risk'),('TRND_RISKS','Tornado risk'),('WFIR_RISKS','Wildfire risk'),('SOVI_SCORE','Social vulnerability'),('RESL_SCORE','Community resilience')]
fig,axs=plt.subplots(2,3,figsize=(12,7.5));cmap='viridis'
for ax,(field,title) in zip(axs.flat,fields):
    gdf.plot(column=field,ax=ax,cmap=cmap,vmin=0,vmax=100,linewidth=.18,edgecolor='#FFFFFF')
    ax.set_title(title,fontweight='bold');ax.axis('off')
    sm=plt.cm.ScalarMappable(norm=colors.Normalize(0,100),cmap=cmap)
    cb=fig.colorbar(sm,ax=ax,orientation='horizontal',fraction=.035,pad=.01);cb.set_label('NRI score (0--100)',fontsize=7);cb.outline.set_visible(False)
fig.suptitle('Florida County Security--Logistics Risk Atlas',fontsize=14,fontweight='bold',y=.98)
fig.subplots_adjust(wspace=.04,hspace=.28,top=.91)
save(fig,'figure_02_risk_atlas')
# Figure 3: scenario phase densities
tr=np.load(RES/'test_scenarios.npz');df=pd.read_csv(ROOT/'data/processed/florida_planning_counties.csv')
D=df.planning_demand.to_numpy();hazards=[('HRCN','Hurricane'),('IFLD','Inland flooding'),('TRND','Tornado'),('WFIR','Wildfire')]
fig,axs=plt.subplots(2,2,figsize=(10.5,7.6))
for ax,(code,title) in zip(axs.flat,hazards):
    idx=np.where(tr['hazard']==['HRCN','IFLD','TRND','WFIR'].index(code))[0]
    xx=(tr['demand'][idx]/D[None,:]).ravel();yy=tr['availability'][idx].ravel()
    hb=ax.hexbin(xx,yy,gridsize=24,bins='log',cmap='cividis',mincnt=1,extent=(.45,1.55,.2,1.03))
    ax.axhline(1,color='white',lw=.7,alpha=.6);ax.axvline(1,color='white',lw=.7,alpha=.6)
    ax.set_title(title,fontweight='bold');ax.set_xlabel('Demand / baseline demand');ax.set_ylabel('Facility availability')
    cb=fig.colorbar(hb,ax=ax,pad=.02);cb.set_label('log observation count',fontsize=7);cb.outline.set_visible(False)
fig.suptitle('Hazard-Conditioned Demand--Availability Phase Space',fontsize=13,fontweight='bold')
fig.subplots_adjust(hspace=.32,wspace=.25,top=.90)
save(fig,'figure_03_scenario_phase')
# Figure 4: network flow maps
bounds=gpd.read_file(ROOT/'data/processed/florida_county_boundaries.geojson')
fig,axs=plt.subplots(1,2,figsize=(12,7))
for ax,name in zip(axs,['DPM','SLARA']):
    bounds.plot(ax=ax,color='#F4F4F4',edgecolor='#C7C7C7',linewidth=.25)
    al=pd.read_csv(RES/f'allocation_{name}.csv');opened=set(al.facility.unique())
    maxdist=al.distance_km.max()
    for _,r in al.iterrows():
        fac=df[df.county==r.facility].iloc[0];cty=df[df.county==r.county].iloc[0]
        ax.plot([fac.longitude,cty.longitude],[fac.latitude,cty.latitude],color=C[name],alpha=.16+.52*r.fraction,lw=.25+2.1*r.fraction,zorder=2)
    sc=ax.scatter(df.longitude,df.latitude,s=4+df.planning_demand/df.planning_demand.max()*45,c=df.social_vulnerability,cmap='plasma',alpha=.50,zorder=3)
    op=df[df.county.isin(opened)]
    ax.scatter(op.longitude,op.latitude,s=150,marker='*',color=C[name],edgecolor='white',linewidth=.8,zorder=5)
    for _,r in op.iterrows():ax.text(r.longitude+.05,r.latitude+.06,r.county,fontsize=6.5,zorder=6)
    ax.set_title(f'{name}: {len(op)} facilities',fontweight='bold');ax.set_aspect('equal');ax.axis('off')
cb=fig.colorbar(sc,ax=axs.ravel().tolist(),orientation='horizontal',fraction=.035,pad=.02);cb.set_label('Social vulnerability; marker area represents risk-adjusted demand');cb.outline.set_visible(False)
fig.suptitle('First-Stage Facility--Allocation Networks',fontsize=13,fontweight='bold')
save(fig,'figure_04_network_flows')
# Figure 5: exceedance curves
fig,ax=plt.subplots(figsize=(8.5,5.5))
for name in METHODS:
    z=np.load(RES/f'solution_{name}.npz');q=np.sort(z['scenario_shortage'])[::-1]
    prob=np.arange(1,len(q)+1)/len(q)
    ax.semilogx(prob,q,lw=1.65 if name=='SLARA' else 1.1,color=C[name],label=name,alpha=.95 if name=='SLARA' else .8)
    if name=='SLARA':ax.fill_between(prob,q,0,where=prob<=.05,color=C[name],alpha=.12,label='SLARA upper 5% tail')
ax.set_xlabel('Exceedance probability (log scale)');ax.set_ylabel('System shortage / baseline demand');ax.set_title('Out-of-Sample Shortfall Exceedance Geometry',fontweight='bold')
ax.legend(ncol=2,frameon=False);clean(ax);save(fig,'figure_05_shortfall_exceedance')
# Figure 6: adaptive separation parallel coordinates
hist=pd.read_csv(RES/'adaptive_history.csv');hist['cumulative_time']=hist.time.cumsum()
metrics=[('scenarios','Training scenarios'),('pool_cvar95','Pool CVaR'),('pool_fill','Pool fill rate'),('cumulative_time','Cumulative time (s)')]
vals=np.column_stack([(hist[c]-hist[c].min())/(hist[c].max()-hist[c].min() or 1) for c,_ in metrics])
fig,ax=plt.subplots(figsize=(8.5,5.2));xs=np.arange(len(metrics))
for pos in xs:
    ax.axvline(pos,color='#AAAAAA',lw=.8,zorder=0)
for i,row in hist.iterrows():
    ax.plot(xs,vals[i],'-o',lw=2,color=plt.cm.viridis(i/3),label=f"Iteration {int(row.iteration)}")
for k,(c,label) in enumerate(metrics):
    lo,hi=hist[c].min(),hist[c].max();ax.text(k,-.10,label,ha='center',fontweight='bold');ax.text(k,-.02,f'{lo:.3g}',ha='center',fontsize=7,color='#666666');ax.text(k,1.02,f'{hi:.3g}',ha='center',fontsize=7,color='#666666')
ax.set_xlim(-.4,3.4);ax.set_ylim(-.18,1.12);ax.set_yticks([]);ax.set_xticks([]);ax.set_title('Violation-Guided Scenario Separation Trajectory',fontweight='bold');ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.17),ncol=4)
fig.subplots_adjust(bottom=.28)
for sp in ax.spines.values():sp.set_visible(False)
save(fig,'figure_06_separation_trajectory')
# Figure 7: risk-equity sensitivity contours
sens=pd.read_csv(RES/'sensitivity_results.csv');fig,axs=plt.subplots(1,2,figsize=(11,4.7))
for ax,col,title,cmap in zip(axs,['fill_rate','fill_gini'],['Service fill rate','Population-weighted fill-rate Gini'],['viridis','magma_r']):
    x=sens.tail_weight.to_numpy();y=sens.equity_weight.to_numpy();z=sens[col].to_numpy()
    gx,gy=np.meshgrid(np.linspace(x.min(),x.max(),120),np.linspace(y.min(),y.max(),120));gz=griddata((x,y),z,(gx,gy),method='linear')
    cf=ax.contourf(gx,gy,gz,levels=14,cmap=cmap);cs=ax.contour(gx,gy,gz,levels=7,colors='white',linewidths=.45,alpha=.7);ax.clabel(cs,fontsize=6,fmt='%.3f')
    ax.scatter(x,y,c='black',s=20,zorder=4);ax.set_xlabel('Tail-risk weight');ax.set_ylabel('Equity weight');ax.set_title(title,fontweight='bold')
    cb=fig.colorbar(cf,ax=ax,pad=.02);cb.outline.set_visible(False)
fig.suptitle('Joint Risk--Equity Preference Surface',fontsize=13,fontweight='bold');fig.subplots_adjust(top=.82,wspace=.28)
save(fig,'figure_07_sensitivity_contours')
# Figure 8: county service dumbbells
sl=pd.read_csv(RES/'county_service_SLARA.csv');cv=pd.read_csv(RES/'county_service_CVaR.csv');tmp=df[['fips','social_vulnerability']].copy();tmp.fips=tmp.fips.astype(str).str.zfill(5)
sl.fips=sl.fips.astype(str).str.zfill(5);cv.fips=cv.fips.astype(str).str.zfill(5)
m=sl.merge(cv[['fips','county_fill_rate']],on='fips',suffixes=('_slara','_cvar')).merge(tmp,on='fips')
m=m.sort_values('social_vulnerability',ascending=False).head(24).sort_values('county_fill_rate_slara')
fig,ax=plt.subplots(figsize=(8.5,8));yy=np.arange(len(m))
for i,(_,r) in enumerate(m.iterrows()):
    color=C['SLARA'] if r.county_fill_rate_slara>=r.county_fill_rate_cvar else C['RO']
    ax.plot([r.county_fill_rate_cvar,r.county_fill_rate_slara],[i,i],color=color,lw=1.3,alpha=.75)
ax.scatter(m.county_fill_rate_cvar,yy,s=32,color=C['CVaR'],label='CVaR',zorder=3);ax.scatter(m.county_fill_rate_slara,yy,s=38,color=C['SLARA'],label='SLARA',zorder=4)
ax.set_yticks(yy,m.county);ax.set_xlabel('Out-of-sample county fill rate');ax.set_title('Service Changes in the 24 Most Socially Vulnerable Counties',fontweight='bold');ax.legend(frameon=False,loc='lower right');clean(ax)
save(fig,'figure_08_vulnerable_dumbbells')
# Figure 9: stress response
stress=pd.read_csv(RES/'stress_response.csv');fig,axs=plt.subplots(1,2,figsize=(11,4.6))
for name in METHODS:
    q=stress[stress.method==name].sort_values('stress_multiplier')
    axs[0].plot(q.stress_multiplier,q.fill_rate,'-o',ms=3.5,lw=1.7 if name=='SLARA' else 1.1,color=C[name],label=name)
    axs[1].plot(q.stress_multiplier,q.cvar95_shortage,'-o',ms=3.5,lw=1.7 if name=='SLARA' else 1.1,color=C[name],label=name)
axs[0].set_ylabel('Fill rate');axs[1].set_ylabel('CVaR$_{0.95}$ shortage')
for ax in axs:ax.set_xlabel(r'Disruption stress multiplier $\gamma$');clean(ax)
axs[0].set_title('Mean service degradation',fontweight='bold');axs[1].set_title('Tail service degradation',fontweight='bold');axs[0].legend(frameon=False,ncol=2)
fig.suptitle('Frozen-Network Response to Intensifying Disruption',fontsize=13,fontweight='bold');fig.subplots_adjust(top=.80,wspace=.25)
save(fig,'figure_09_stress_response')
# Figure 10: budget paths in service-equity space
bud=pd.read_csv(RES/'budget_results.csv');fig,ax=plt.subplots(figsize=(8,5.5))
for name in ['DPM','SAA','CVaR','SLARA']:
    q=bud[bud.method==name].sort_values('p')
    ax.plot(q.fill_rate,q.fill_gini,'-',color=C[name],lw=1,alpha=.65)
    ax.scatter(q.fill_rate,q.fill_gini,s=25+q.p*13,color=C[name],label=name,alpha=.85,edgecolor='white',linewidth=.7)
    offsets={'DPM':{6:(-.025,-.008),7:(.003,.006),8:(.003,.002)},
             'SAA':{6:(-.028,-.007),7:(-.022,-.009),8:(-.022,.004)},
             'CVaR':{6:(-.032,.005),7:(-.012,.009),8:(.004,.002)},
             'SLARA':{6:(.004,0),7:(-.022,.008),8:(.003,.004)}}
    for _,r in q.iterrows():
        dx,dy=offsets.get(name,{}).get(int(r.p),(.002,.002))
        ax.text(r.fill_rate+dx,r.fill_gini+dy,f"p={int(r.p)}",fontsize=7,color=C[name])
ax.set_xlabel('Out-of-sample fill rate');ax.set_ylabel('Fill-rate Gini (lower is fairer)');ax.set_title('Facility-Budget Paths in Service--Equity Space',fontweight='bold');ax.legend(frameon=False);clean(ax)
save(fig,'figure_10_budget_paths')
# Figure 11: ablation parallel coordinates
ab=pd.read_csv(RES/'ablation_results.csv');main=pd.read_csv(RES/'main_comparison.csv');full=main[main.method=='SLARA'].copy();full['method']='SLARA'
ab=pd.concat([full,ab],ignore_index=True)
metrics=[('fill_rate','Fill',1),('cvar95_shortage','Tail control',-1),('fill_gini','Equity',-1),('high_risk_redundancy','Redundancy',1),('solution_time_s','Speed',-1)]
V=[]
for c,_,direction in metrics:
    x=ab[c].to_numpy(float);x=np.log1p(x) if c=='solution_time_s' else x
    z=(x-x.min())/(x.max()-x.min() or 1);V.append(z if direction==1 else 1-z)
V=np.column_stack(V);fig,ax=plt.subplots(figsize=(9,5.3));xs=np.arange(len(metrics))
for k in xs:ax.axvline(k,color='#CCCCCC',lw=.7,zorder=0)
for i,r in ab.iterrows():ax.plot(xs,V[i],'-o',ms=4,lw=2 if r.method=='SLARA' else 1.1,color=C.get(r.method,'#333333'),label=r.method,alpha=.9)
ax.set_xticks(xs,[m[1] for m in metrics]);ax.set_yticks([0,.5,1],['Less preferred','Mid','More preferred']);ax.set_ylim(-.08,1.08);ax.set_title('Ablation Profiles: Direction-Aligned Desirability',fontweight='bold');ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,-.15));clean(ax)
fig.subplots_adjust(bottom=.28)
save(fig,'figure_11_ablation_profiles')
print('Generated 11 figures in PDF and PNG formats.')
