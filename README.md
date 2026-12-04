# SLARA Supplementary Material | SLARA 补充材料

**Language / 语言：** [English](#english) · [简体中文](#chinese)

---

<a id="english"></a>

## English

This archive accompanies *Security–Logistics Adaptive Robust Allocation: Equity-Aware Emergency Network Design with FEMA National Risk Index Data*.

### Inspect the evidence

- Start with `results/main_comparison.csv` for the six-model comparison. The allocation and county-service CSVs give the corresponding facility-to-county assignments and county-level outcomes.
- `data/raw/` contains the December 2025 FEMA National Risk Index snapshot for Florida and the service metadata. The exact query is in `code/download_data.py`. The snapshot covers 67 counties.
- `data/processed/` contains the derived planning inputs, geographic boundaries, distance matrix and provenance. Demand, cost and capacity fields used by the model are planning constructs.
- `results/training_scenarios.npz` contains the 36 enriched training scenarios. `results/test_scenarios.npz` contains 2,000 independent test scenarios. Both store demand, availability and hazard arrays. The solution archives, solver logs, run metadata and experiment CSVs document model outputs, settings and sensitivity analyses.
- `manuscript/generated/` contains the generated LaTeX tables and numerical macros. The current manuscript's Figure 1 is supplied as `artwork/figure_01_framework.jpg`. The original plotting script also writes an earlier design of this schematic. Use the supplied artwork for Figure 1 and the plotting script for the empirical figures.

### Reproduce the experiments

Run the commands below from the extracted archive directory, using a working copy. Experiment and reporting scripts write to the same locations as the archived outputs. The original environment used Python 3.12.12 and the HiGHS solver through SciPy. Package versions are in `requirements.txt`; run metadata are in `results/runtime_environment.json` and `results/experiment_metadata.json`.

```bash
python -m pip install -r requirements.txt
python code/test_separation.py
python code/prepare_data.py
python code/run_main_experiment.py
python code/run_additional_experiments.py
python code/make_figures.py
python code/make_tables.py
```

To regenerate just the empirical figures and tables, run the last two commands against the archived data and results. To verify the source file on a system with `sha256sum`, run `sha256sum -c SHA256SUMS.txt` from `data/raw/`. The archived snapshot supports offline analysis after dependencies are installed. The optional download script queries a live service and can overwrite the snapshot; use a separate copy for a fresh retrieval. Solver runtime and time-limited solutions can vary by machine.

[↑ Back to language selection](#slara-supplementary-material--slara-补充材料)

---

<a id="chinese"></a>

## 简体中文

本压缩包是论文 *Security–Logistics Adaptive Robust Allocation: Equity-Aware Emergency Network Design with FEMA National Risk Index Data*（基于 FEMA 国家风险指数数据的安全—物流自适应鲁棒分配：面向公平性的应急网络设计）的配套补充材料。

### 查看研究证据与文件

- 建议从 `results/main_comparison.csv` 开始，查看六种模型的对比结果。分配结果 CSV 和县级服务结果 CSV 分别提供设施到县域的对应分配关系及县域层面的服务结果。
- `data/raw/` 存放 2025 年 12 月 Florida（佛罗里达州）的 FEMA National Risk Index（国家风险指数）数据快照及服务元数据。获取数据所用的准确查询代码位于 `code/download_data.py`。数据快照覆盖全部 67 个县。
- `data/processed/` 存放衍生的规划输入、地理边界、距离矩阵及数据来源追溯信息。模型使用的需求、成本与容量字段属于规划模型中的构造参数。
- `results/training_scenarios.npz` 包含经过扩充的 36 个训练情景；`results/test_scenarios.npz` 包含 2,000 个独立测试情景。两个文件均保存需求、设施可用性与灾害类型数组。解文件、求解器日志、运行元数据和实验结果 CSV 记录了模型输出、计算设置及敏感性分析结果。
- `manuscript/generated/` 包含自动生成的 LaTeX 表格及数值宏。当前论文 Figure 1 对应的图像文件为 `artwork/figure_01_framework.jpg`。原有绘图脚本也会生成该示意图的早期版本。请使用所提供的图像文件作为 Figure 1，并使用绘图脚本生成其他实证结果图。

### 复现实验

请在**解压后的材料根目录**中、使用一份**工作副本**运行以下命令。实验脚本与报告生成脚本会向归档结果所在的相同路径写入输出。原始实验环境使用 Python 3.12.12，并通过 SciPy 调用 HiGHS 求解器。依赖包版本记录在 `requirements.txt`；运行环境与实验元数据分别保存在 `results/runtime_environment.json` 和 `results/experiment_metadata.json`。

```bash
python -m pip install -r requirements.txt
python code/test_separation.py
python code/prepare_data.py
python code/run_main_experiment.py
python code/run_additional_experiments.py
python code/make_figures.py
python code/make_tables.py
```

如果仅需重新生成实证图表和表格，可在已有归档数据与结果的基础上运行最后两条命令。对于支持 `sha256sum` 的系统，可在 `data/raw/` 目录中运行 `sha256sum -c SHA256SUMS.txt` 来校验源数据文件。安装依赖后，归档数据快照支持离线分析。可选的数据下载脚本会访问在线服务，并可能覆盖归档快照；如果要重新获取数据，请使用单独的副本。不同计算机上的求解时间和限时求解结果可能存在差异。

[↑ 返回语言选择](#slara-supplementary-material--slara-补充材料)
