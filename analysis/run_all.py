#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_all.py
==========
SKILL “ha-fertosphere-repro” 的一键执行器（工作流编排 + 调用记录）。
按顺序调用 analysis/00–06，并在网页资源生成后复核 QC 门，最终写出：
  - outputs/workflow_log.md      （人类可读的工作流调用记录）
  - outputs/skill_invocation.json（机器可读的步骤、耗时、产出、QC 门结果）
"""
import os, sys, json, time, subprocess, datetime, platform

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'outputs')
os.makedirs(OUT, exist_ok=True)

STEPS = [
    ('Step 1 数字化', '00_digitize_figures.py', ['data/raw/digitized_plot_data.csv'], '图形数字化：刻度标定 + 颜色分割，输出 426 行原始数字化表'),
    ('Step 2 预处理', '01_preprocess.py', ['data/processed/tidy_measurements.csv', 'data/processed/pac_validation.csv', 'data/processed/p_fractions_wide.csv', 'data/processed/derived_indicators.csv'], '类型规范化、PAC 派生与交叉验证、磷组分闭合校验、派生指标'),
    ('Step 3 统计', '02_statistics.py', ['outputs/tables/anova_reconstructed.csv', 'outputs/tables/spatial_significance.csv', 'outputs/tables/spatial_enriched_radius.csv'], '汇总统计量双因素 ANOVA 重建 + 空间富集 LSD 检验 + 富集半径判定'),
    ('Step 4 结论核验', '03_claims.py', ['outputs/tables/claim_verification.csv'], '21 条原文定量结论逐条核对'),
    ('Step 5 复现绘图', '04_figures.py', ['outputs/figures/repro_01_totalP_migration.png', 'outputs/figures/repro_02_olsen_pac.png', 'outputs/figures/repro_03_p_fractions.png', 'outputs/figures/repro_04_mbc_mbp.png', 'outputs/figures/repro_05_spatial_olsen.png', 'outputs/figures/repro_06_spatial_tp.png', 'outputs/figures/repro_07_pac_validation.png'], 'matplotlib 重绘 7 张复现图'),
    ('Step 6 质量门（初检）', '05_qc.py', ['outputs/tables/qc_checks.csv', 'outputs/qc_report.json'], '执行 QC01–QC12 质量检查（阻断级失败即中止；网页资源检查在导出后复核）'),
    ('Step 7 导出网页数据', '06_export_site_data.py', ['docs/assets/data/charts.json', 'docs/assets/data/anova.json', 'docs/assets/data/claims.json', 'docs/assets/data/qc.json', 'docs/assets/data/meta.json'], '导出交互图表 JSON 与图片资源到 docs/'),
]

started = datetime.datetime.now().astimezone()
log = []
print(f'=== SKILL ha-fertosphere-repro | run at {started.isoformat()} ===')
for title, script, outputs, desc in STEPS:
    t0 = time.time()
    print(f'>>> {title}: {script}')
    p = subprocess.run([sys.executable, os.path.join(HERE, script)], cwd=ROOT, capture_output=True, text=True)
    dt = time.time() - t0
    ok = p.returncode == 0
    missing = [o for o in outputs if not os.path.exists(os.path.join(ROOT, o))]
    log.append(dict(step=title, script=f'analysis/{script}', description=desc, returncode=p.returncode,
                    duration_s=round(dt, 2), outputs=outputs, outputs_missing=missing,
                    stdout_tail=p.stdout.strip().splitlines()[-3:] if p.stdout.strip() else []))
    print(f'    rc={p.returncode} ({dt:.1f}s) missing={missing}')
    if not ok:
        print(p.stdout[-2000:]); print(p.stderr[-2000:])
        break

# final QC re-check (so QC11 sees docs/), then refresh site JSON so QC results shown on the page are the final ones
p = subprocess.run([sys.executable, os.path.join(HERE, '05_qc.py')], cwd=ROOT, capture_output=True, text=True)
qc_ok = p.returncode == 0
if qc_ok:
    subprocess.run([sys.executable, os.path.join(HERE, '06_export_site_data.py')], cwd=ROOT, capture_output=True, text=True)
qc_report = json.load(open(os.path.join(OUT, 'qc_report.json'))) if os.path.exists(os.path.join(OUT, 'qc_report.json')) else {}

finished = datetime.datetime.now().astimezone()
inv = {
    'skill': {'name': 'ha-fertosphere-repro', 'version': '1.0.0', 'path': 'skills/ha-fertosphere-repro/SKILL.md'},
    'invoker': 'analysis/run_all.py',
    'started_at': started.isoformat(), 'finished_at': finished.isoformat(),
    'duration_s': round((finished - started).total_seconds(), 2),
    'python': platform.python_version(), 'platform': platform.platform(),
    'steps': log,
    'qc_gate': {'passed': qc_ok, 'n_checks': qc_report.get('n_checks'), 'n_passed': qc_report.get('n_passed'),
                'all_blockers_passed': qc_report.get('all_blockers_passed'), 'blockers_failed': qc_report.get('blockers_failed', [])},
}
json.dump(inv, open(os.path.join(OUT, 'skill_invocation.json'), 'w'), ensure_ascii=False, indent=2)
if os.path.isdir(os.path.join(ROOT, 'docs', 'assets', 'data')):
    json.dump(inv, open(os.path.join(ROOT, 'docs', 'assets', 'data', 'invocation.json'), 'w'), ensure_ascii=False, indent=2)

# human-readable log
lines = []
lines.append('# 工作流调用记录（Workflow Invocation Log）\n')
lines.append(f'- **SKILL**：`ha-fertosphere-repro` v1.0.0（`skills/ha-fertosphere-repro/SKILL.md`）')
lines.append(f'- **调用方式**：`python analysis/run_all.py`（按 SKILL.md §3 顺序驱动 00→06 脚本）')
lines.append(f'- **运行时间**：{started.strftime("%Y-%m-%d %H:%M:%S %Z")} → {finished.strftime("%H:%M:%S")}（{inv["duration_s"]} s）')
lines.append(f'- **运行环境**：Python {platform.python_version()} / {platform.system()} {platform.release()}')
lines.append(f'- **质量门结果**：{qc_report.get("n_passed")}/{qc_report.get("n_checks")} 项通过；阻断级失败：{qc_report.get("blockers_failed")}\n')
lines.append('| 步骤 | 执行脚本 | 耗时 (s) | 返回码 | 产出文件 | 说明 |')
lines.append('|---|---|---:|---:|---|---|')
for s in log:
    lines.append(f'| {s["step"]} | `{s["script"]}` | {s["duration_s"]} | {s["returncode"]} | ' +
                 ', '.join(f'`{o}`' for o in s['outputs']) + f' | {s["description"]} |')
lines.append('\n## 关键中间输出（stdout 摘要）\n')
for s in log:
    if s['stdout_tail']:
        lines.append(f'### {s["step"]} — `{s["script"]}`')
        lines.append('```text')
        lines.extend(s['stdout_tail'])
        lines.append('```')
lines.append('\n## 质量门清单（QC01–QC12）\n')
if os.path.exists(os.path.join(OUT, 'tables', 'qc_checks.csv')):
    lines.append('| 编号 | 检查项 | 期望 | 实测 | 级别 | 结果 |')
    lines.append('|---|---|---|---|---|---|')
    import csv
    for r in csv.DictReader(open(os.path.join(OUT, 'tables', 'qc_checks.csv'), encoding='utf-8')):
        lines.append(f'| {r["id"]} | {r["item"]} | {r["expected"]} | {r["actual"]} | {r["level"]} | {"✅ 通过" if r["passed"]=="True" else "❌ 未通过"} |')
lines.append('\n> 本记录由 `analysis/run_all.py` 自动生成；机器可读版本见 `outputs/skill_invocation.json`。')
open(os.path.join(OUT, 'workflow_log.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

print(f'\n=== finished in {inv["duration_s"]} s; QC gate passed = {qc_ok} ===')
if not qc_ok:
    sys.exit(1)