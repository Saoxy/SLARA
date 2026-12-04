# 原始实验输出说明

- `main_comparison.csv`：六个主模型在相同 2,000 个独立测试情景上的结果。
- `adaptive_history.csv`：18、24、30 情景上的三次分离求解，以及 36 情景上的最终求解。
- `ablation_results.csv`：五项组件消融。
- `sensitivity_results.csv`：九组尾部风险权重与公平权重组合。
- `budget_results.csv`：六、七、八设施预算比较。
- `sample_size_results.csv`：12、24、36 训练情景比较。
- `stress_response.csv`：五档中断强度下的冻结网络评价。
- `solution_*.npz`：设施向量、分配向量、县级满足率、情景短缺、未满足量和交付量。
- `allocation_*.csv`：正分配边的可读长表。
- `county_service_*.csv`：县级服务结果。
- `training_scenarios.npz`：36 个唯一训练情景。
- `test_scenarios.npz`：2,000 个独立测试情景。
- `experiment_metadata.json`：种子、情景数量、模型规模和求解设置。

`mip_gap=0` 表示在指定容差内获得最优性证明。正 gap 表示限时返回的可行 incumbent，不代表全局最优。不同模型的目标函数结构不同，不应直接跨模型比较 `objective` 数值。

`fill_rate` 为跨全部测试情景按需求汇总后的满足率；Bootstrap 区间采用相同的汇总口径。`cvar95_shortage` 为情景系统短缺分布上尾 5% 的均值。所有结果均由代码执行产生。
