# 腐殖酸如何提升磷肥肥际的磷素有效性？——核心图表复现与交互可视化

> 课程作业 · 复现安徽农业大学 2026 届本科毕业论文《腐殖酸对磷肥肥际中心/边缘磷素有效性的影响》（作者：牛韵博；指导教师：景建元）的核心图表与统计结论，并沉淀为一套可复用的自建 SKILL 工作流。

- **公开网页（GitHub Pages）**：`https://niuyunbo.github.io/ha-fertosphere-p-repro/`
- **SKILL 定义**：`skills/ha-fertosphere-repro/SKILL.md`（镜像：`.claude/skills/ha-fertosphere-repro/SKILL.md`、`.agent/skills/ha-fertosphere-repro/SKILL.md`）
- **工作流调用记录**：`outputs/workflow_log.md`、`outputs/skill_invocation.json`
- **交互式分析报告**：`docs/index.html`（纯静态、无外部 CDN，ECharts 已本地化）

---

## 1. 科研问题与复现来源

论文通过 90 天培养试验，研究**腐殖酸（HA）**对两种施磷方式下肥际**中心（PFFC，4.53 g P₂O₅/kg）**与**边缘（PFFE，1.28 g P₂O₅/kg）**磷素有效性的影响。本项目的复现任务回答 5 个问题：

| 编号 | 研究问题 | 对应原文图表 |
|---|---|---|
| Q1 | HA 是否减少肥料磷的累积迁移？迁移了多少？ | 图 3 |
| Q2 | HA 是否提高肥际 Olsen-P 与磷活化系数 PAC？ | 图 4 |
| Q3 | HA 是否促进稳定磷向活性磷转化？ | 图 5 |
| Q4 | HA 如何影响微生物量碳/磷比（MBC/MBP）？ | 图 6 |
| Q5 | HA 是否扩大 Olsen-P / TP 的显著富集半径？ | 图 7 |

**数据来源与诚实性声明**：论文未公开原始数据。正文中 10 张 Origin 图以矢量 EMF 嵌于 `.docx`，项目将其 400 dpi 渲染后**像素数字化**（刻度标定 + Origin 配色分割），重建出 **426 条** 观测记录（每个点为图上的均值与标准误近似）。所有统计量均为**基于图形数字化的重建**，不是原始试验数据；与原文的偏差已在 `outputs/tables/claim_verification.csv` 与网页“结论核验”中逐条披露。

## 2. 自建 SKILL 工作流设计（`ha-fertosphere-repro` v1.0.0）

SKILL.md 明确定义了：**任务目标 Q1–Q5 → 输入数据规范（10 张图清单、426 行字段表）→ 分析与绘图步骤 Step 0–6 → 质量检查 QC01–QC12 → 输出格式 → 诚实性边界 → 复现命令**。

```
skills/ha-fertosphere-repro/SKILL.md     ← 工作流“说明书”（AI 可读、可复用）
        │  按 SKILL 驱动执行
        ▼
analysis/run_all.py                      ← 唯一入口：按 Step 0–6 顺序调用并记录调用日志
 ├─ 00_digitize_figures.py   图形数字化：刻度线性标定 + 颜色分割 → 426 行 raw 数据
 ├─ 01_preprocess.py         预处理：单位/命名规整、PAC 交叉校验、磷组分归一化、派生指标
 ├─ 02_statistics.py         统计重建：双因素 ANOVA（n=3，SE→SD）、空间 LSD、显著富集半径
 ├─ 03_claims.py             结论核验：21 条原文论断逐条对照（一致/基本一致/部分一致/未复现）
 ├─ 04_figures.py            复现绘图：7 张 220 dpi 图（matplotlib）
 ├─ 05_qc.py                 质量门 QC01–QC12（blocker 失败即中止）
 └─ 06_export_site_data.py   导出 docs/assets/data/*.json + 图片，生成交互站点数据
```

**质量检查标准（摘要）**：数字化记录完整（426 行）；原点/刻度标定单调；无缺失与重复；PAC 交叉校验（施肥处理 MAE < 0.5 pp、最大 < 1.5 pp）；累积迁移均值与原文偏差 ≤ 0.1 pp；ANOVA 方向一致率 ≥ 80% 且不一致项只能是交互项；富集半径 ≥ 10/12 一致；结论核验无“不一致”；7 张复现图可读；网页资源自包含、无外部 CDN。

## 3. 核心结果（调用 SKILL 跑出的数字）

| 维度 | 原文 | 复现 | 判定 |
|---|---|---|---|
| 累积迁移三时期平均（PFFE / PFFE+HA / PFFC / PFFC+HA） | 1.6 / 2.4 / 5.1 / 6.4 % | 1.58 / 2.36 / 5.15 / 6.40 % | 一致（最大偏差 0.05 pp） |
| PAC 随时间相对降幅（PFFC；45 vs 15 / 90 vs 45） | −39.5% / −40.4% | −39.6% / −39.0% | 一致（量级） |
| 稳定磷降低（PFFC+HA 较 PFFC，45 / 90 天） | −2.4 / −0.1 pp | −2.49 / −0.06 pp | 一致 |
| Olsen-P 显著富集半径（PFFE / +HA / PFFC / +HA） | 3/4/4/5→5/6 mm 等 12 组 | 11/12 一致（PFFC+HA 15 天边界 4 vs 5 mm，LSD p≈0.06） | 基本一致 |
| 双因素 ANOVA 显著项（P<0.01） | 原文标注全部 P<0.01 | 26/30 一致；4 项不一致均为 Time×Treatment 交互（Total P、累积迁移） | 主效应 20/20 一致 |
| 结论核验 | — | 21 条：一致 14、基本一致 3、部分一致 2、未复现 2、不一致 0 | 2 条“未复现”为摘要中“+10.7%、+0.40 mm、+0.84 mm”，超出图表信息，无法由图形核验 |

**质量门**：QC01–QC12 共 12 项，最终 12/12 通过（阻断级失败 0 项）；整个工作流运行约 18 秒。

## 4. 网页报告（`docs/`）

GitHub Pages 直接发布 `docs/` 目录（`.nojekyll`）。页面为中文、纯静态、移动端自适应，包含：

1. **6 个交互式图表**（ECharts，本地库）：总磷/累积迁移四视图切换（含原文均值参照线）；Olsen-P/PAC 四视图（PAC 同时叠加计算值与图 4 数字化值）；磷组分堆叠柱（边缘/中心切换）；MBC/MBP 分组柱（两面板）；**肥际 1–8 mm 空间分布浏览器**（Olsen-P/TP × PFFE/PFFC × 15/45/90 天 × 3 处理，实时显示显著富集半径）；PAC 计算值 vs 数字化值校验散点（1:1 线）。
2. **原文 vs 复现图库**：10 张原图渲染 vs 7 张复现图并排对照。
3. **统计检验表**：30 项重建 ANOVA（F、p、偏 η²、是否显著、与原文是否一致），可按图表筛选。
4. **结论核验表**：21 条论断逐条对照与备注，可按判定筛选。
5. **质量检查面板**与**SKILL 工作流调用记录**（读取 `outputs/skill_invocation.json` 的实际耗时/步骤/QC 结果）。

## 5. 目录结构

```
ha-fertosphere-p-repro/
├─ skills/ha-fertosphere-repro/SKILL.md   # 自建 SKILL 定义（主）
├─ .claude/skills/…  .agent/skills/…      # 兼容镜像
├─ analysis/                              # 00–06 分析与绘图脚本 + run_all.py
├─ data/raw/thesis_figures/               # 论文原图 400 dpi 渲染（10 张）
├─ data/raw/digitized_plot_data.csv       # 数字化原始表（426 行）
├─ data/processed/                        # 清洗后的 tidy 数据、PAC 校验、派生指标
├─ outputs/
│   ├─ figures/                           # 7 张复现图（PNG, 220 dpi）
│   ├─ tables/                            # ANOVA、空间 LSD、富集半径、结论核验、QC 表
│   ├─ results.json  qc_report.json
│   ├─ skill_invocation.json              # 工作流调用记录（机器可读）
│   └─ workflow_log.md                    # 工作流调用记录（人读）
├─ docs/                                  # GitHub Pages 站点（index.html + assets/）
├─ README.md  LICENSE  requirements.txt
```

## 6. 本地复现

```bash
pip install -r requirements.txt
python analysis/run_all.py                 # 约 18 s：数字化 → 预处理 → 统计 → 核验 → 绘图 → QC → 导出
python -m http.server 8000 --directory docs   # 浏览器打开 http://localhost:8000
```

> 页面通过 `fetch` 读取本地 JSON，需经 HTTP 服务访问（直接 `file://` 打开无效）。

## 7. 部署到 GitHub Pages

```bash
gh repo create ha-fertosphere-p-repro --public --source=. --remote=origin --push
# 在仓库 Settings → Pages：Source 选 “Deploy from a branch”，Branch 选 main / 目录选 /docs
# 或用 API：
gh api -X POST repos/<user>/ha-fertosphere-p-repro/pages -f 'source[branch]=main' -f 'source[path]=/docs'
```

本仓库已部署至 GitHub Pages（账号 `niuyunbo`，仓库 `ha-fertosphere-p-repro`，发布目录 `main` 分支 `/docs`）；`docs/assets/js/app.js` 顶部的 `GH_USER` 已设置为真实用户名，网页内 GitHub 仓库 / SKILL / 日志链接均可直接跳转。

## 8. 引用与致谢

- 原文：牛韵博. 腐殖酸对磷肥肥际中心/边缘磷素有效性的影响[D]. 合肥：安徽农业大学, 2026.（指导教师：景建元）
- 本仓库仅用于课程学习与方法复现；图形数字化重建值可能与原始数据存在偏差，引用请以原文与原始数据为准。

## 9. 许可

代码与文档采用 [MIT License](LICENSE)。论文原图版权归原作者所有，此处仅用于学术复现与评论。