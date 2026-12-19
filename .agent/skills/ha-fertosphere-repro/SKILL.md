---
name: ha-fertosphere-repro
description: 复现《腐殖酸对磷肥肥际中心/边缘磷素有效性的影响》核心图表与统计结论的端到端数据分析与可视化工作流。适用于给定论文矢量图（Fig.3–Fig.7），需要完成“图形数字化 → 数据清洗与派生指标 → 汇总统计量方差分析重建 → 复现绘图 → 质量检查 → 交互网页发布”的任务；当用户要求复现该论文图表、核对文中统计结论、或按 ai4s 课程作业要求执行自建 SKILL 工作流时触发。
---

# HA-Fertosphere Reproduction SKILL

> 课程作业自建 SKILL：把一篇土壤学本科毕业论文的 5 组核心图（10 个面板/子图）变成**可执行、可校验、可复现**的数据分析与可视化工作流。

## 1. 任务目标（Task Goal）

以安徽农业大学本科毕业论文《腐殖酸对磷肥肥际中心/边缘磷素有效性的影响》（2026，指导教师：景建元）为复现对象，回答 5 个问题并给出可交互网页：

| 编号 | 科学问题 | 对应原文图表 | 核心指标 |
|---|---|---|---|
| Q1 | 腐殖酸（HA）是否促进肥际磷向周围土壤迁移？ | 图3（总磷 + 累积迁移百分数） | Total P (g/kg)、Cumulative migration (%) |
| Q2 | HA 是否提高肥际土层的磷素有效性、延缓磷固定？ | 图4（Olsen-P + 磷活化系数 PAC） | Olsen-P (mg/kg)、PAC (%) = Olsen-P/(TP×1000)×100 |
| Q3 | HA 如何改变肥际土层磷组分构成？ | 图5（活性磷 / 中度活性磷 / 稳定磷） | 各组分占总磷比例 (%) |
| Q4 | HA 是否缓解微生物对磷的固持？ | 图6（MBC/MBP 比值） | MBC/MBP ratio |
| Q5 | HA 是否扩大肥际周围 Olsen-P / TP 的显著富集区？ | 图7（0–8 mm 空间切片） | 各距离 Olsen-P、TP (mg/kg)、显著富集半径 (mm) |

**设计原则**：不伪造原始重复数据；一切数值可由仓库内公开文件重算得到；原文报告值与复现值的偏差逐条记录并给出判定。

## 2. 输入数据规范（Input Data Spec）

### 2.1 必需输入 A：论文图形（推荐路径）
- 位置：`data/raw/thesis_figures/`，共 10 个 400 dpi PNG（由论文 DOCX 内嵌 Origin 矢量 EMF 经 LibreOffice 400 dpi 渲染并裁白边得到）：

| 文件 | 原文图 | 内容 |
|---|---|---|
| `fig3_TotalP_AB.png` | 图3 上排 A/B | 肥际边缘（PFFE 组）/ 中心（PFFC 组）总磷动态 |
| `fig3_cumulative_migration.png` | 图3 下排 | 肥际磷累积迁移百分数（PFFE 组 / PFFC 组） |
| `fig4_OlsenP_PAC.png` | 图4 A–D | Olsen-P（上排）与 PAC（下排） |
| `fig5_P_fractions_edge.png` | 图5 左 | 边缘组（CK / PFFE / PFFE+HA）磷组分堆叠柱 |
| `fig5_P_fractions_center.png` | 图5 右 | 中心组（CK / PFFC / PFFC+HA）磷组分堆叠柱 |
| `fig6_MBC_MBP_ratio.png` | 图6 | MBC/MBP 比值（边缘 / 中心两组） |
| `fig7_OlsenP_spatial_center.png` | 图7 | 中心组周围 1–8 mm Olsen-P（15/45/90 天三面板） |
| `fig7_OlsenP_spatial_edge.png` | 图7 | 边缘组周围 1–8 mm Olsen-P |
| `fig7_TP_spatial_center.png` | 图7 | 中心组周围 1–8 mm TP |
| `fig7_TP_spatial_edge.png` | 图7 | 边缘组周围 1–8 mm TP |

- 命名、dpi、面板布局必须与本仓库一致，否则 `00_digitize_figures.py` 中像素坐标需重新标定。
- 图中配色必须为 Origin 默认：折线系列灰 `(81,81,81)` / 紫 `(129,95,169)` / 绿 `(72,179,72)`；柱状填充橙 `(253,200,151)` / 绿 `(157,215,157)` / 紫 `(194,178,214)`。

### 2.2 必需输入 B（或直接使用）：数字化原始表 `data/raw/digitized_plot_data.csv`
由 `analysis/00_digitize_figures.py` 生成、共 426 行，字段规范：

| 字段 | 类型 | 取值 / 单位 | 说明 |
|---|---|---|---|
| `figure` | str | `Fig.3` / `Fig.4` / `Fig.5` / `Fig.6` / `Fig.7` | 原文图号 |
| `panel` | str | `A`–`D` / `stacked` / `PFFE` / `PFFC` / `spatial` | 子图标识 |
| `variable` | str | `total_p`, `cumulative_migration`, `olsen_p`, `pac_digitized`, `active_p`, `slowly_available_p`, `stable_p`, `mbc_mbp_ratio`, `olsen_p_spatial`, `tp_spatial` | 指标 |
| `unit` | str | `g/kg`, `%`, `mg/kg`, `ratio`, `%` | 单位 |
| `group` | str | `edge` / `center` / `PFFE` / `PFFC` | 肥际边缘组 / 中心组 |
| `treatment` | str | `CK`, `PFFE`, `PFFE+HA`, `PFFC`, `PFFC+HA` | 处理 |
| `time_day` | int | 15 / 45 / 90 | 培养天数 |
| `distance_mm` | int/空 | 1–8（仅 Fig.7） | 距肥际界面距离 |
| `mean` | float | — | 均值（数字化读数） |
| `se` | float | — | 标准误（图中误差线；CK 无可见误差线时记 0） |
| `source_file` | str | — | 来源图像文件名 |

**完整性约束**：总记录数 = 426；其中 Fig.3 总磷 18、累积迁移 12；Fig.4 Olsen-P 18、PAC 18；Fig.5 54；Fig.6 18；Fig.7 4×72 = 288。`mean`、`time_day` 不允许缺失。

### 2.3 可选输入 C：原始重复数据（若作者后续公开）
若 `data/raw/raw_replicates.csv` 存在（字段：variable, group, treatment, time_day, distance_mm, replicate, value），则 Step 3 应以原始数据做经典双因素 ANOVA 与 Tukey HSD，替代“汇总统计量重建”，并在报告中注明数据来源变化。

## 3. 工作流步骤（Workflow Steps）

> 一键执行：`python analysis/run_all.py`（等价于下述 6 步顺序执行并写日志）。

### Step 0 — 环境与输入检查
- Python ≥ 3.10，依赖：`numpy pandas scipy matplotlib pillow`（见 `requirements.txt`）。
- 检查 10 张输入图是否存在、尺寸 > 800 px；检查输出目录可写。
- 失败即终止并报告缺失文件，不得用占位数据继续。

### Step 1 — 图形数字化（`analysis/00_digitize_figures.py`）
1. 读取 400 dpi PNG；在像素层面检测左纵轴（长竖直黑线）与底横轴（长水平黑线）确定面板区域。
2. 检测纵轴刻度线（左轴向外短线）与横轴刻度线，**用图中刻度标签值**建立 `value = A·y + B` 线性标定（最小二乘）。
3. 柱状图：Origin 三色分割（容差 |ΔR|+|ΔG|+|ΔB| ≤ 12）→ 列投影定位每根柱 → 行扫描判定每段主色；
   段边界取相邻色块中点，误差线取柱顶以上连续黑色竖线顶端。图例区（右上角色块）必须屏蔽，否则会与数据柱合并。
4. 堆叠柱：同柱内按橙（活性）→绿（缓慢）→紫（稳定）分段，边界取相邻段中点；底/顶取坐标轴基线与柱顶外框。
5. 折线图：系列颜色分割 → 在横轴刻度 x 处取中心 3 列内颜色的连通像素簇（符号 + 误差线）→ 簇中点即均值锚点，簇上下极值之差的一半换算为 SE。
6. 输出 `data/raw/digitized_plot_data.csv`，并断言各数据集记录数与 2.2 一致。

**数字化精度**：约 0.3%–1% 满量程；低值贴轴区（如中心组 CK 的 Olsen-P，数值 ~3–5 mg/kg 而量程 1500）像素不确定度大，须在 QC 中单列说明。

### Step 2 — 预处理与派生指标（`analysis/01_preprocess.py`）
1. 类型规范化，写入 `data/processed/tidy_measurements.csv`；固定 `n_replicates = 3`（原文 2.3 节：每处理 9 次重复，每时期取 3 个重复）。
2. 计算 PAC：`PAC(%) = Olsen-P(mg/kg) / (TP(g/kg)×1000) × 100`，与图4 下排直接数字化的 `pac_digitized` 逐点比对 → `data/processed/pac_validation.csv`。
3. 磷组分闭合校验：`active + slowly + stable` 应 = 100%±1 pp；随后归一化（`*_norm`）消除数字化残差 → `data/processed/p_fractions_wide.csv`。
4. 生成派生指标表 `data/processed/derived_indicators.csv`：累积迁移均值、HA 效应差值、PAC 相对降幅、稳定磷/活性磷差值、MBC/MBP 差值。
5. 写出 `data/processed/preprocess_qc.json`（PAC 一致性、闭合性、累积迁移均值）。

### Step 3 — 统计重建（`analysis/02_statistics.py`）
1. **汇总统计量双因素方差分析**（Time × Treatment，平衡设计 n=3）：
   - `SS_A = b·n·Σ(mean_A − grand)²`，`SS_B = a·n·Σ(mean_B − grand)²`；
   - `SS_AB = n·Σ(mean_AB − mean_A − mean_B + grand)²`；
   - `SS_error = (n−1)·Σ SD_ij²`，其中 `SD_ij = SE_ij × √n`；`df_error = a·b·(n−1)`；
   - `F = MS/MS_error`，`p = F.sf`，效应量 `partial η² = SS/(SS+SS_error)`。
   - 覆盖：Fig.3 总磷（2 组）、累积迁移（2 组，2 处理）、Fig.4 Olsen-P（2 组）、PAC（2 组）、Fig.6 MBC/MBP（2 组）。
   - 输出 `outputs/tables/anova_reconstructed.csv`，与原文图内标注（各面板 `P(Time)<0.01`、`P(Treatment)<0.01`、`P(Time×Treatment)<0.01`）逐项比对显著性方向。
2. **空间富集显著性**（复现图7 的 a/b/c 字母逻辑）：在每个 `变量×组×天×距离` 下，对 CK / 不加 HA / 加 HA 三个处理用 `SD=SE×√3` 计算合并误差 `MSE`（df=6），以 LSD 对比各处理与同距离 CK：`t=(mean_treat−mean_CK)/√(2·MSE/3)`，`p=2·t.sf(|t|,6)`；显著条件 `p<0.05 且差值>0`。
3. **显著富集半径**：从 1 mm 起连续显著的最大距离；输出 `spatial_significance.csv`、`spatial_enriched_radius.csv`。

### Step 4 — 复现绘图（`analysis/04_figures.py`）
用数字化数据重绘（**不是原文截图**），220 dpi PNG 输出到 `outputs/figures/`：
- `repro_01_totalP_migration.png`（对应图3，2×2）
- `repro_02_olsen_pac.png`（对应图4，PAC 面板叠加数字化菱形点作对照）
- `repro_03_p_fractions.png`（对应图5，堆叠柱 + 归一化占比标注）
- `repro_04_mbc_mbp.png`（对应图6，分组柱 + SE）
- `repro_05_spatial_olsen.png`、`repro_06_spatial_tp.png`（对应图7，2 组 × 3 天，标题标注重建富集半径）
- `repro_07_pac_validation.png`（PAC 计算值 vs 数字化值 1:1 校验散点）

### Step 5 — 结论核验与质量门（`analysis/03_claims.py`、`analysis/05_qc.py`）
1. 逐条抽取原文正文/摘要的定量结论，与复现值比对，按舍入粒度判定 `一致 / 基本一致 / 部分一致 / 不一致 / 未复现` → `outputs/tables/claim_verification.csv`。
2. 执行第 4 节全部 QC 检查，写 `outputs/tables/qc_checks.csv` 与 `outputs/qc_report.json`；任一 **阻断级（blocker）** 检查失败则退出码非 0，不得进入发布步骤。

### Step 6 — 导出网页数据与报告（`analysis/06_export_site_data.py` + `docs/`）
1. 将绘图数据、统计表、QC、claims 导出为 `docs/assets/data/*.json`；复制复现图至 `docs/assets/figures/`、原文图至 `docs/assets/source/`。
2. `docs/index.html` + `docs/assets/js/app.js` + `docs/assets/css/style.css`（本地 vendored `echarts.min.js`，无外部 CDN 依赖）构成 GitHub Pages 站点：交互式折线（带误差棒）、堆叠柱、分组柱、空间距离浏览器、PAC 校验散点、ANOVA/结论/QC 表格、SKILL 工作流说明。
3. `docs/.nojekyll` 确保下划线开头文件原样发布；Pages 设置为 `main` 分支 `/docs` 目录。

## 4. 质量检查标准（Quality Checklist）

| 编号 | 检查项 | 阈值 / 期望 | 级别 |
|---|---|---|---|
| QC01 | 数字化记录完整性 | 426 行；各数据集计数 = 18/12/18/18/54/18/288 | blocker |
| QC02 | 关键字段缺失 | `time_day`、`mean` 缺失 = 0 | blocker |
| QC03 | 磷组分闭合 | 每柱三组分之和 ∈ [99, 101]%（实测 99.98–99.99） | blocker |
| QC04 | PAC 交叉验证（HA/非HA 处理，n=12） | 最大绝对偏差 < 1.5 pp；平均绝对偏差 < 0.5 pp | blocker |
| QC05 | PAC 交叉验证（CK 低值贴轴点，n=6） | 单列报告，偏差 < 1.5 pp，不计入阈值判定 | info |
| QC06 | 累积迁移均值 vs 原文 | 四个处理均值偏差 ≤ 0.1 pp | blocker |
| QC07 | 双因素 ANOVA 方向一致性 | 与原文标注一致项 ≥ 80%（实测 26/30 = 86.7%）；不一致项仅允许出现在交互项并须解释 | blocker |
| QC08 | 显著富集半径复现率 | Olsen-P 12 个时点-处理组合 ≥ 10/12 一致（实测 11/12；边界项 1 个） | blocker |
| QC09 | 结论核验 | 无“不一致”判定；部分一致 / 未复现项必须有文字说明 | blocker |
| QC10 | 图形输出 | 7 张 PNG 均存在、可被 PIL 打开、> 30 KB | blocker |
| QC11 | 网页资源自包含 | `docs/assets/js/echarts.min.js` 存在；`index.html` 无 `http` 外链脚本/样式；数据 JSON 均可解析 | blocker |
| QC12 | 视觉抽检 | 随机抽 10 个数字化点与原文图读数核对，误差 ≤ 1% 满量程 | warning |

## 5. 输出格式（Output Format）

```
data/raw/digitized_plot_data.csv         # 426 行数字化原始表
data/processed/*.csv|json                # 清洗表、PAC 校验、磷组分宽表、派生指标、预处理 QC
outputs/tables/anova_reconstructed.csv   # 30 行检验 + 残差行
outputs/tables/spatial_significance.csv  # var×group×day×treatment×distance 检验明细
outputs/tables/spatial_enriched_radius.csv
outputs/tables/claim_verification.csv    # 21 条结论核验
outputs/tables/qc_checks.csv             # QC 清单与结果
outputs/figures/repro_*.png              # 7 张复现图
outputs/results.json                     # 汇总：stats / claims / meta / qc / charts 数据源
outputs/qc_report.json
outputs/workflow_log.md                  # 工作流调用记录（时间、步骤、输入输出、QC 门结果）
docs/                                    # GitHub Pages 站点（index.html + assets/）
```

`outputs/results.json` 顶层键：`meta`、`stats{anova[], enriched_radius[]}`、`claims[]`、`claim_summary`、`qc`。

## 6. 边界与诚实性声明（Guardrails）

- **不得编造原始重复值**：原文仅公开图形（均值±SE，n=3）。本工作流所有推断均为“图形数字化 + 汇总统计量重建”，须在报告与网页显著位置注明。
- 重建 ANOVA 的残差项来自数字化 SE，对误差线极小的处理（如 CK）分辨力有限，因此交互项检验的统计功效与原文 SPSS 原始数据结果可能有差异；只报告方向一致性比例，不宣称得到与原文完全相同的 F/p。
- 数字化精度以“满量程百分比”表述；贴轴低值点（中心组 CK 的 Olsen-P）须单独说明，不得用于强结论。
- 原文摘要中超出图表信息的指标（累积迁移量 +10.7%、迁移距离 +0.40 mm、有效半径 +0.84 mm）标注为“未复现（超出图表信息）”，不得伪造复现值。
- 原始论文版权归作者所有；本仓库仅以数字化数据与重绘图表用于教学复现，网页中注明来源与性质（课程作业复现，非原文作者发布）。

## 7. 复现命令

```bash
pip install -r requirements.txt
python analysis/run_all.py        # 依次执行 00→06 并执行 QC 门，写 outputs/workflow_log.md
# 本地预览网页
python -m http.server 8000 --directory docs
```

## 8. 版本

- skill version: 1.0.0
- 适用论文：安徽农业大学本科毕业论文《腐殖酸对磷肥肥际中心/边缘磷素有效性的影响》（2026）
- 更新日期：2026-12-19