"""Generate editable LaTeX tables and result macros from raw experiment outputs."""
from pathlib import Path
import json
import numpy as np,pandas as pd
ROOT=Path(__file__).resolve().parents[1];RES=ROOT/'results';OUT=ROOT/'manuscript/generated';OUT.mkdir(exist_ok=True)
def w(name,text):(OUT/name).write_text(text)
def pct(x,d=2):return f'{100*x:.{d}f}\\%'
def num(x,d=3):return f'{x:.{d}f}'
def sec(x):return f'{x:.1f}'
# Data summary
s=pd.read_csv(ROOT/'data/processed/descriptive_statistics.csv')
lines=['\\scriptsize','\\setlength{\\tabcolsep}{2pt}','\\begin{tabularx}{\\textwidth}{>{\\raggedright\\arraybackslash}Xlrrrrr}','\\toprule','Field & Unit & Mean & SD & Minimum & Median & Maximum \\\\','\\midrule']
for _,r in s.iterrows():
    big=max(abs(r[['mean','std','min','median','max']].astype(float)))>1e5
    fmt=lambda x:f'{x:,.0f}' if big else f'{x:,.2f}'
    unit=str(r.unit).replace('USD','USD').replace('residents','residents')
    lines.append(f"{r.field} & {unit} & {fmt(r['mean'])} & {fmt(r['std'])} & {fmt(r['min'])} & {fmt(r['median'])} & {fmt(r['max'])} \\\\")
lines+=['\\bottomrule','\\end{tabularx}'];w('table_data_summary.tex','\n'.join(lines))
# Main comparison
m=pd.read_csv(RES/'main_comparison.csv').set_index('method').loc[['DPM','RWPM','SAA','RO','CVaR','SLARA']].reset_index()
lines=['\\small','\\begin{tabularx}{\\textwidth}{lYYYYYYYY}','\\toprule',
'Method & Fill & CVaR & 5th-pct. fill & Gini & $\\Delta_V$ & $C_R$ & Time (s) & MIP gap \\\\','\\midrule']
for _,r in m.iterrows():
    name='\\textbf{SLARA}' if r.method=='SLARA' else r.method
    lines.append(f"{name} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {pct(r.p05_fill)} & {r.fill_gini:.3f} & {pct(r.vulnerable_fill_gap)} & {pct(r.high_risk_redundancy,0)} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabularx}','\\vspace{2pt}','\\raggedright\\footnotesize $C_R$ is realized two-facility coverage in the highest-risk tercile; $\\Delta_V$ is the vulnerable-county fill-rate gap.'];w('table_main_comparison.tex','\n'.join(lines))
# Scenario-bootstrap uncertainty, using the same pooled-fill definition as the point estimate.
lines=['\\small','\\begin{tabularx}{\\textwidth}{lYY}','\\toprule','Method & Pooled fill, 95\\% interval & CVaR$_{.95}$ shortage, 95\\% interval \\\\','\\midrule']
for _,r in m.iterrows():
    lines.append(f"{r.method} & {pct(r.fill_rate)} [{pct(r.fill_ci_low)}, {pct(r.fill_ci_high)}] & {pct(r.cvar95_shortage)} [{pct(r.cvar_ci_low)}, {pct(r.cvar_ci_high)}] \\\\")
lines+=['\\bottomrule','\\end{tabularx}'];w('table_uncertainty.tex','\n'.join(lines))
# Ablation
ab=pd.read_csv(RES/'ablation_results.csv');sl=m[m.method=='SLARA'];ab=pd.concat([sl,ab],ignore_index=True)
lines=['\\small','\\begin{tabularx}{\\textwidth}{lYYYYYYY}','\\toprule','Model & Fill & CVaR$_{.95}$ & Gini & $C_R$ & Time (s) & MIP gap & $n_S$ \\\\','\\midrule']
for _,r in ab.iterrows():
    ns=int(r.get('scenario_count',36)) if pd.notna(r.get('scenario_count',36)) else 36
    lines.append(f"{r.method} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {r.fill_gini:.3f} & {pct(r.high_risk_redundancy,0)} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} & {ns} \\\\")
lines+=['\\bottomrule','\\end{tabularx}'];w('table_ablation.tex','\n'.join(lines))
# Sensitivity
sens=pd.read_csv(RES/'sensitivity_results.csv');q=sens.sort_values(['tail_weight','equity_weight'])
lines=['\\small','\\begin{tabular}{rrrrrrrr}','\\toprule','Tail wt. & Equity wt. & Fill & CVaR$_{.95}$ & Gini & $\\Delta_V$ & Time (s) & MIP gap \\\\','\\midrule']
for _,r in q.iterrows():lines.append(f"{r.tail_weight:.1f} & {r.equity_weight:.1f} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {r.fill_gini:.3f} & {pct(r.vulnerable_fill_gap)} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabular}'];w('table_sensitivity.tex','\n'.join(lines))
# Budget
budget=pd.read_csv(RES/'budget_results.csv');q=budget.sort_values(['method','p'])
lines=['\\small','\\begin{tabularx}{\\textwidth}{lrrYYYYY}','\\toprule','Model & $p$ & Scenarios & Fill & CVaR$_{.95}$ & Gini & Time (s) & MIP gap \\\\','\\midrule']
for _,r in q.iterrows():lines.append(f"{r.method} & {int(r.p)} & {int(r.scenario_count)} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {r.fill_gini:.3f} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabularx}'];w('table_budget.tex','\n'.join(lines))
# Sample sizes
sample=pd.read_csv(RES/'sample_size_results.csv');q=sample.sort_values('scenario_count')
lines=['\\small','\\begin{tabular}{rrrrrr}','\\toprule','Scenarios & Fill & CVaR$_{.95}$ & Gini & Time (s) & MIP gap \\\\','\\midrule']
for _,r in q.iterrows():lines.append(f"{int(r.scenario_count)} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {r.fill_gini:.3f} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabular}'];w('table_sample_size.tex','\n'.join(lines))
# Facilities selected by each main method
lines=['\\small','\\begin{tabularx}{\\textwidth}{lX}','\\toprule','Model & Opened counties \\\\','\\midrule']
for name in m.method:
    al=pd.read_csv(RES/f'allocation_{name}.csv');fac=sorted(al.facility.unique())
    lines.append(f"{name} & {', '.join(fac)} \\\\")
lines+=['\\bottomrule','\\end{tabularx}'];w('table_facilities.tex','\n'.join(lines))
# Computational details
lines=['\\small','\\begin{tabular}{lrrrrr}','\\toprule','Model & Variables & Constraints & Objective & Time (s) & MIP gap \\\\','\\midrule']
for _,r in m.iterrows():lines.append(f"{r.method} & {int(r.variables):,} & {int(r.constraints):,} & {r.objective:.5f} & {r.solution_time_s:.1f} & {r.mip_gap:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabular}'];w('table_computational.tex','\n'.join(lines))
# Extreme stress comparison
stress=pd.read_csv(RES/'stress_response.csv');q=stress[stress.stress_multiplier==1.4]
lines=['\\small','\\begin{tabular}{lrrrr}','\\toprule','Model & Fill & CVaR$_{.95}$ & 5th-pct. fill & Gini \\\\','\\midrule']
for _,r in q.iterrows():lines.append(f"{r.method} & {pct(r.fill_rate)} & {pct(r.cvar95_shortage)} & {pct(r.p05_fill)} & {r.fill_gini:.3f} \\\\")
lines+=['\\bottomrule','\\end{tabular}'];w('table_extreme_stress.tex','\n'.join(lines))
# Numeric macros used by the prose
sl=m.set_index('method').loc['SLARA'];cv=m.set_index('method').loc['CVaR'];dp=m.set_index('method').loc['DPM'];saa=m.set_index('method').loc['SAA'];rw=m.set_index('method').loc['RWPM'];ro=m.set_index('method').loc['RO']
macros={
'SLARAFill':pct(sl.fill_rate),'SLARACvar':pct(sl.cvar95_shortage),'SLARAGini':f'{sl.fill_gini:.3f}',
'SLARAVGap':pct(sl.vulnerable_fill_gap),'SLARARedundancy':pct(sl.high_risk_redundancy,0),'SLARATime':f'{sl.solution_time_s:.1f}',
'SLARAPfive':pct(sl.p05_fill),'SLARATravel':f'{sl.travel_index:.3f}','SLARAMipGap':f'{sl.mip_gap:.2e}',
'CVaRFill':pct(cv.fill_rate),'CVaRCvar':pct(cv.cvar95_shortage),'CVaRGini':f'{cv.fill_gini:.3f}',
'CVaRPfive':pct(cv.p05_fill),'CVaRRedundancy':pct(cv.high_risk_redundancy,0),
'RWPMFill':pct(rw.fill_rate),'RWPMCvar':pct(rw.cvar95_shortage),'RWPMGini':f'{rw.fill_gini:.3f}','RWPMRedundancy':pct(rw.high_risk_redundancy,0),
'SAACvar':pct(saa.cvar95_shortage),'SAAGini':f'{saa.fill_gini:.3f}',
'ROFill':pct(ro.fill_rate),'ROCvar':pct(ro.cvar95_shortage),'ROGini':f'{ro.fill_gini:.3f}','ROPfive':pct(ro.p05_fill),
'DPMFill':pct(dp.fill_rate),'DPMCvar':pct(dp.cvar95_shortage),'DPMRedundancy':pct(dp.high_risk_redundancy,0),'SAAFill':pct(saa.fill_rate),
'TailReductionVsDPM':f'{100*(dp.cvar95_shortage-sl.cvar95_shortage)/dp.cvar95_shortage:.1f}',
'TailReductionVsCVaR':f'{100*(cv.cvar95_shortage-sl.cvar95_shortage)/cv.cvar95_shortage:.1f}',
'GiniReductionVsCVaR':f'{100*(cv.fill_gini-sl.fill_gini)/cv.fill_gini:.1f}',
'FillChangeVsDPM':f'{100*(sl.fill_rate-dp.fill_rate):+.2f}',
'FillChangeVsCVaR':f'{100*(sl.fill_rate-cv.fill_rate):+.2f}',
'SLARAVariables':f'{int(sl.variables):,}','SLARAConstraints':f'{int(sl.constraints):,}',
'NoRedundancyFill':pct(ab.set_index('method').loc['NoRedundancy','fill_rate']),
'NoRedundancyCvar':pct(ab.set_index('method').loc['NoRedundancy','cvar95_shortage']),
'NoEquityGini':f"{ab.set_index('method').loc['NoEquity','fill_gini']:.3f}",
'NoRiskFill':pct(ab.set_index('method').loc['NoRisk','fill_rate']),
'NoTailFill':pct(ab.set_index('method').loc['NoTail','fill_rate']),
'NoTailGini':f"{ab.set_index('method').loc['NoTail','fill_gini']:.3f}",
'SensFillMin':pct(sens.fill_rate.min()),'SensFillMax':pct(sens.fill_rate.max()),
'SensGiniMin':f'{sens.fill_gini.min():.3f}','SensGiniMax':f'{sens.fill_gini.max():.3f}',
'BudgetSixFill':pct(budget[(budget.method=='SLARA')&(budget.p==6)].fill_rate.iloc[0]),
'BudgetSevenFill':pct(budget[(budget.method=='SLARA')&(budget.p==7)].fill_rate.iloc[0]),
'BudgetEightFill':pct(budget[(budget.method=='SLARA')&(budget.p==8)].fill_rate.iloc[0]),
'BudgetSixGini':f"{budget[(budget.method=='SLARA')&(budget.p==6)].fill_gini.iloc[0]:.3f}",
'BudgetEightGini':f"{budget[(budget.method=='SLARA')&(budget.p==8)].fill_gini.iloc[0]:.3f}",
'SampleFillMin':pct(sample.fill_rate.min()),'SampleFillMax':pct(sample.fill_rate.max()),
'StressDPMFill':pct(stress[(stress.method=='DPM')&(stress.stress_multiplier==1.4)].fill_rate.iloc[0]),
'StressSLARAFill':pct(stress[(stress.method=='SLARA')&(stress.stress_multiplier==1.4)].fill_rate.iloc[0]),
'StressROFill':pct(stress[(stress.method=='RO')&(stress.stress_multiplier==1.4)].fill_rate.iloc[0]),
'StressCVaRFill':pct(stress[(stress.method=='CVaR')&(stress.stress_multiplier==1.4)].fill_rate.iloc[0]),
'StressCVaRCvar':pct(stress[(stress.method=='CVaR')&(stress.stress_multiplier==1.4)].cvar95_shortage.iloc[0]),
'StressSLARAGini':f"{stress[(stress.method=='SLARA')&(stress.stress_multiplier==1.4)].fill_gini.iloc[0]:.3f}",
'StressROGini':f"{stress[(stress.method=='RO')&(stress.stress_multiplier==1.4)].fill_gini.iloc[0]:.3f}",
'StressCVaRGini':f"{stress[(stress.method=='CVaR')&(stress.stress_multiplier==1.4)].fill_gini.iloc[0]:.3f}"
}
w('numbers.tex','\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items()))
print('Generated LaTeX tables and result macros.')
