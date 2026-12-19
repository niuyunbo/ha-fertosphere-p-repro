# 工作流调用记录（Workflow Invocation Log）

- **SKILL**：`ha-fertosphere-repro` v1.0.0（`skills/ha-fertosphere-repro/SKILL.md`）
- **调用方式**：`python analysis/run_all.py`（按 SKILL.md §3 顺序驱动 00→06 脚本）
- **运行时间**：2026-12-19 13:24:54 +08 → 13:25:12（17.91 s）
- **运行环境**：Python 3.12.11 / Linux 6.6.95.bck.4-rc6-amd64
- **质量门结果**：12/12 项通过；阻断级失败：[]

| 步骤 | 执行脚本 | 耗时 (s) | 返回码 | 产出文件 | 说明 |
|---|---|---:|---:|---|---|
| Step 1 数字化 | `analysis/00_digitize_figures.py` | 9.66 | 0 | `data/raw/digitized_plot_data.csv` | 图形数字化：刻度标定 + 颜色分割，输出 426 行原始数字化表 |
| Step 2 预处理 | `analysis/01_preprocess.py` | 0.43 | 0 | `data/processed/tidy_measurements.csv`, `data/processed/pac_validation.csv`, `data/processed/p_fractions_wide.csv`, `data/processed/derived_indicators.csv` | 类型规范化、PAC 派生与交叉验证、磷组分闭合校验、派生指标 |
| Step 3 统计 | `analysis/02_statistics.py` | 1.08 | 0 | `outputs/tables/anova_reconstructed.csv`, `outputs/tables/spatial_significance.csv`, `outputs/tables/spatial_enriched_radius.csv` | 汇总统计量双因素 ANOVA 重建 + 空间富集 LSD 检验 + 富集半径判定 |
| Step 4 结论核验 | `analysis/03_claims.py` | 0.38 | 0 | `outputs/tables/claim_verification.csv` | 21 条原文定量结论逐条核对 |
| Step 5 复现绘图 | `analysis/04_figures.py` | 3.81 | 0 | `outputs/figures/repro_01_totalP_migration.png`, `outputs/figures/repro_02_olsen_pac.png`, `outputs/figures/repro_03_p_fractions.png`, `outputs/figures/repro_04_mbc_mbp.png`, `outputs/figures/repro_05_spatial_olsen.png`, `outputs/figures/repro_06_spatial_tp.png`, `outputs/figures/repro_07_pac_validation.png` | matplotlib 重绘 7 张复现图 |
| Step 6 质量门（初检） | `analysis/05_qc.py` | 0.57 | 0 | `outputs/tables/qc_checks.csv`, `outputs/qc_report.json` | 执行 QC01–QC12 质量检查（阻断级失败即中止；网页资源检查在导出后复核） |
| Step 7 导出网页数据 | `analysis/06_export_site_data.py` | 0.78 | 0 | `docs/assets/data/charts.json`, `docs/assets/data/anova.json`, `docs/assets/data/claims.json`, `docs/assets/data/qc.json`, `docs/assets/data/meta.json` | 导出交互图表 JSON 与图片资源到 docs/ |

## 关键中间输出（stdout 摘要）

### Step 1 数字化 — `analysis/00_digitize_figures.py`
```text
[OK] wrote 426 digitized records -> /home/user/Doubao/chats/38461106421412098/ha-fertosphere-p-repro/data/raw/digitized_plot_data.csv
```
### Step 2 预处理 — `analysis/01_preprocess.py`
```text
            mbc_mbp_HA_vs_CK   PFFC   PFFC+HA vs CK       45  -3.91 ratio                 -
       mbc_mbp_HA_minus_base   PFFC PFFC+HA vs PFFC       90   1.86 ratio                 +
            mbc_mbp_HA_vs_CK   PFFC   PFFC+HA vs CK       90  -1.43 ratio                 -
```
### Step 3 统计 — `analysis/02_statistics.py`
```text
                      PFFC+HA    5.0  6.0  6.0
                PFFE  PFFE       2.0  3.0  3.0
                      PFFE+HA    3.0  3.0  4.0
```
### Step 4 结论核验 — `analysis/03_claims.py`
```text
        C18                 摘要     0.40 mm / 0.84 mm                                 —    mm            未复现（超出图表信息）

Summary: {'total': 21, 'consistent_or_basic': 18, 'out_of_scope': 2}
```
### Step 5 复现绘图 — `analysis/04_figures.py`
```text
   repro_05_spatial_olsen.png
   repro_06_spatial_tp.png
   repro_07_pac_validation.png
```
### Step 6 质量门（初检） — `analysis/05_qc.py`
```text
QC12               视觉/文本抽检（13 项原文定量结论独立核对）    True warning                                                                                                                                                                                   C1–C16 全部方向一致；最大偏差出现在 C6（-39.0% vs -40.4%，1.4 pp，相对误差 3.5%）

QC passed 12/12; blockers failed: []
```
### Step 7 导出网页数据 — `analysis/06_export_site_data.py`
```text
[OK] site data exported to /home/user/Doubao/chats/38461106421412098/ha-fertosphere-p-repro/docs/assets/data
    ['anova.json', 'charts.json', 'claims.json', 'invocation.json', 'meta.json', 'qc.json']
```

## 质量门清单（QC01–QC12）

| 编号 | 检查项 | 期望 | 实测 | 级别 | 结果 |
|---|---|---|---|---|---|
| QC01 | 数字化记录完整性（总行数=426 且各指标计数匹配） | 426 行；{'total_p': 18, 'cumulative_migration': 12, 'olsen_p': 18, 'pac_digitized': 18, 'active_p': 18, 'slowly_available_p': 18, 'stable_p': 18, 'mbc_mbp_ratio': 18, 'olsen_p_spatial': 144, 'tp_spatial': 144} | 426 行；{"tp_spatial": 144, "olsen_p_spatial": 144, "slowly_available_p": 18, "total_p": 18, "olsen_p": 18, "pac_digitized": 18, "mbc_mbp_ratio": 18, "stable_p": 18, "active_p": 18, "cumulative_migration": 12} | blocker | ✅ 通过 |
| QC02 | 关键字段缺失（time_day、mean） | 0 | 0 | blocker | ✅ 通过 |
| QC03 | 磷组分闭合（活性+缓慢+稳定） | |sum−100| ≤ 1.0 pp | 最大偏差 0.02 pp；范围 99.98–99.99 | blocker | ✅ 通过 |
| QC04 | PAC 交叉验证（PFFE/PFFC ± HA，n=12） | 最大偏差 < 1.5 pp 且平均偏差 < 0.5 pp | 最大 0.82 pp，平均 0.21 pp | blocker | ✅ 通过 |
| QC05 | PAC 交叉验证（CK 贴轴低值点，n=6） | 偏差 < 1.5 pp（仅报告，不计入阈值） | 最大 0.96 pp，平均 0.49 pp | info | ✅ 通过 |
| QC06 | 累积迁移均值 vs 原文报告值 | 最大偏差 ≤ 0.1 pp | 复现 1.58 / 2.36 / 5.15 / 6.40；最大偏差 0.05 pp | blocker | ✅ 通过 |
| QC07 | 双因素 ANOVA 方向一致性（与图内 P<0.01 标注） | ≥ 80% 一致；不一致项须为交互项 | 26/30 = 86.7%；不一致：Fig.3 Total P/edge/Time×Treatment(p=0.276); Fig.3 Total P/center/Time×Treatment(p=0.0136); Fig.3 Cumulative migration/edge/Time×Treatment(p=0.528); Fig.3 Cumulative migration/center/Time×Treatment(p=0.988) | blocker | ✅ 通过 |
| QC08 | Olsen-P 显著富集半径复现率（3 组×3 天+HA组 共 12 个） | ≥ 10/12 完全一致 | 11/12 一致；PFFE: 原文 3/3/3 vs 复现 3/3/3; PFFE+HA: 原文 4/4/4 vs 复现 4/4/4; PFFC: 原文 4/5/5 vs 复现 4/5/5; PFFC+HA: 原文 5/6/6 vs 复现 4/6/6 | blocker | ✅ 通过 |
| QC09 | 结论核验（无"不一致"判定；部分一致/未复现均附说明） | 0 条不一致；附注完整 | 共 21 条；不一致 0 条；部分一致/未复现 4 条（均有说明） | blocker | ✅ 通过 |
| QC10 | 复现图形输出完整性（7 张 PNG 可读且 >30 KB） | 7/7 通过 | repro_01_totalP_migration.png: 233 KB; repro_02_olsen_pac.png: 225 KB; repro_03_p_fractions.png: 148 KB; repro_04_mbc_mbp.png: 71 KB; repro_05_spatial_olsen.png: 168 KB; repro_06_spatial_tp.png: 162 KB; repro_07_pac_validation.png: 79 KB | blocker | ✅ 通过 |
| QC11 | 网页资源自包含（本地 echarts 存在、无外部 CDN 脚本/样式） | 通过 | echarts 1006 KB；外部依赖: 无 | blocker | ✅ 通过 |
| QC12 | 视觉/文本抽检（13 项原文定量结论独立核对） | 方向全部一致；主要量值偏差 ≤ 舍入粒度+0.7 pp | C1–C16 全部方向一致；最大偏差出现在 C6（-39.0% vs -40.4%，1.4 pp，相对误差 3.5%） | warning | ✅ 通过 |

> 本记录由 `analysis/run_all.py` 自动生成；机器可读版本见 `outputs/skill_invocation.json`。
