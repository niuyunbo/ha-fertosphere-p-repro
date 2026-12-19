#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
01_preprocess.py
================
读取数字化后的原始绘图数据 (data/raw/digitized_plot_data.csv)，完成：
  - 类型规范化与缺失值处理
  - 派生指标计算：PAC(磷活化系数) = Olsen-P / (TP×1000) × 100
  - 与原文图4中直接绘出的 PAC 面板交叉验证
  - 磷组分归一化与闭合校验（活性+中度活性+稳定 ≈ 100%）
  - 肥际磷累积迁移均值、PAC 相对降幅、腐殖酸效应差值等派生指标
输出至 data/processed/ 与 outputs/tables/。
"""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, 'data', 'raw', 'digitized_plot_data.csv')
PROC = os.path.join(ROOT, 'data', 'processed')
TAB = os.path.join(ROOT, 'outputs', 'tables')
os.makedirs(PROC, exist_ok=True); os.makedirs(TAB, exist_ok=True)

df = pd.read_csv(RAW)
df['time_day'] = df['time_day'].astype(int)
df['distance_mm'] = pd.to_numeric(df['distance_mm'], errors='coerce')
df['mean'] = df['mean'].astype(float)
df['se'] = pd.to_numeric(df['se'], errors='coerce')
df['n_replicates'] = 3  # 原文 2.3 节：每处理重复 9 次，每时期每处理取 3 个重复
df.to_csv(os.path.join(PROC, 'tidy_measurements.csv'), index=False)

# ------------------------------------------------------------------ PAC
tp = df[df.variable == 'total_p'][['group', 'treatment', 'time_day', 'mean', 'se']].rename(
    columns={'mean': 'total_p_g_kg', 'se': 'total_p_se'})
ol = df[df.variable == 'olsen_p'][['group', 'treatment', 'time_day', 'mean', 'se']].rename(
    columns={'mean': 'olsen_p_mg_kg', 'se': 'olsen_p_se'})
pac_calc = tp.merge(ol, on=['group', 'treatment', 'time_day'])
pac_calc['pac_calc'] = pac_calc['olsen_p_mg_kg'] / (pac_calc['total_p_g_kg'] * 1000) * 100
pac_dig = df[df.variable == 'pac_digitized'][['group', 'treatment', 'time_day', 'mean']].rename(
    columns={'mean': 'pac_digitized'})
pac = pac_calc.merge(pac_dig, on=['group', 'treatment', 'time_day'])
pac['diff_pp'] = pac['pac_calc'] - pac['pac_digitized']
pac['abs_diff_pp'] = pac['diff_pp'].abs()
pac['included_in_qc'] = pac['treatment'] != 'CK'  # CK 的 Olsen-P 紧贴坐标轴、符号被坐标轴裁切，读数不确定度大，不纳入阈值判定
pac.to_csv(os.path.join(PROC, 'pac_validation.csv'), index=False)

# ------------------------------------------------------------------ P fractions
pf = df[df.variable.isin(['active_p', 'slowly_available_p', 'stable_p'])].copy()
wide = pf.pivot_table(index=['group', 'treatment', 'time_day'], columns='variable', values='mean').reset_index()
wide = wide.rename(columns={'active_p': 'active_pct', 'slowly_available_p': 'slowly_pct', 'stable_p': 'stable_pct'})
wide['sum_pct'] = wide['active_pct'] + wide['slowly_pct'] + wide['stable_pct']
for c in ['active_pct', 'slowly_pct', 'stable_pct']:
    wide[c.replace('_pct', '_norm')] = wide[c] / wide['sum_pct'] * 100
wide.to_csv(os.path.join(PROC, 'p_fractions_wide.csv'), index=False)

# ------------------------------------------------------------------ derived indicators
rows = []
# (a) cumulative migration mean across days and HA effect
cm = df[df.variable == 'cumulative_migration']
for grp in ['edge', 'center']:
    sub = cm[cm.group == grp]
    for trt in sub.treatment.unique():
        m = sub[sub.treatment == trt]['mean'].mean()
        rows.append(dict(indicator='cumulative_migration_mean', group=grp, treatment=trt, time_day='15-90',
                         value=round(m, 2), unit='%', thesis_reported=({'PFFE': 1.6, 'PFFE+HA': 2.4, 'PFFC': 5.1, 'PFFC+HA': 6.4}[trt])))
    base = 'PFFE' if grp == 'edge' else 'PFFC'
    a = sub[sub.treatment == base].set_index('time_day')['mean']
    b = sub[sub.treatment == base + '+HA'].set_index('time_day')['mean']
    for day in [15, 45, 90]:
        rows.append(dict(indicator='cumulative_migration_HA_gain', group=grp, treatment=f'{base}+HA vs {base}',
                         time_day=day, value=round(b[day] - a[day], 2), unit='pp', thesis_reported='0.6~0.9 / 1.2~1.3'))

# (b) PAC relative change (%)
for grp in ['edge', 'center']:
    sub = pac[pac.group == grp]
    for trt in sub.treatment.unique():
        if trt == 'CK':
            continue
        s = sub[sub.treatment == trt].set_index('time_day')['pac_calc']
        rows.append(dict(indicator='pac_decline_45_vs_15', group=grp, treatment=trt, time_day='45 vs 15',
                         value=round((s[45] / s[15] - 1) * 100, 1), unit='%', thesis_reported=None))
        rows.append(dict(indicator='pac_decline_90_vs_45', group=grp, treatment=trt, time_day='90 vs 45',
                         value=round((s[90] / s[45] - 1) * 100, 1), unit='%', thesis_reported=None))

# (c) stable P difference HA - non-HA (percentage points)
for grp, base in [('PFFE', 'PFFE'), ('PFFC', 'PFFC')]:
    sub = wide[wide.group == grp]
    s = sub.pivot(index='time_day', columns='treatment', values='stable_norm')
    for day in [15, 45, 90]:
        rows.append(dict(indicator='stable_p_HA_minus_base', group=grp, treatment=f'{base}+HA vs {base}', time_day=day,
                         value=round(s.loc[day, base + '+HA'] - s.loc[day, base], 2), unit='pp', thesis_reported=None))

# (d) active P difference HA - non-HA
for grp, base in [('PFFE', 'PFFE'), ('PFFC', 'PFFC')]:
    sub = wide[wide.group == grp]
    s = sub.pivot(index='time_day', columns='treatment', values='active_norm')
    for day in [15, 45, 90]:
        rows.append(dict(indicator='active_p_HA_minus_base', group=grp, treatment=f'{base}+HA vs {base}', time_day=day,
                         value=round(s.loc[day, base + '+HA'] - s.loc[day, base], 2), unit='pp', thesis_reported=None))

# (e) MBC/MBP ratio HA - non-HA and reduction vs CK
mb = df[df.variable == 'mbc_mbp_ratio']
for grp, base in [('PFFE', 'PFFE'), ('PFFC', 'PFFC')]:
    sub = mb[mb.group == grp]
    s = sub.pivot(index='time_day', columns='treatment', values='mean')
    for day in [15, 45, 90]:
        rows.append(dict(indicator='mbc_mbp_HA_minus_base', group=grp, treatment=f'{base}+HA vs {base}', time_day=day,
                         value=round(s.loc[day, base + '+HA'] - s.loc[day, base], 2), unit='ratio', thesis_reported='+'))
        rows.append(dict(indicator='mbc_mbp_HA_vs_CK', group=grp, treatment=f'{base}+HA vs CK', time_day=day,
                         value=round(s.loc[day, base + '+HA'] - s.loc[day, 'CK'], 2), unit='ratio', thesis_reported='-'))
derived = pd.DataFrame(rows)
derived.to_csv(os.path.join(PROC, 'derived_indicators.csv'), index=False)

# ------------------------------------------------------------------ QC summary
qc = {
    'n_raw_records': int(len(df)),
    'n_records_with_missing_numeric': int(df[['time_day', 'mean']].isna().any(axis=1).sum()),
    'pac_validation': {
        'n_pairs': int(len(pac)),
        'n_pairs_included_in_qc': int(pac.included_in_qc.sum()),
        'mean_abs_diff_pp_all': round(float(pac.abs_diff_pp.mean()), 3),
        'mean_abs_diff_pp_included': round(float(pac.loc[pac.included_in_qc, 'abs_diff_pp'].mean()), 3),
        'max_abs_diff_pp_included': round(float(pac.loc[pac.included_in_qc, 'abs_diff_pp'].max()), 3),
        'max_abs_diff_pp_all': round(float(pac.abs_diff_pp.max()), 3),
        'max_abs_diff_row_included': pac.loc[pac.loc[pac.included_in_qc, 'abs_diff_pp'].idxmax()].drop(['abs_diff_pp']).to_dict(),
        'note_cn': 'CK 的 Olsen-P 紧贴纵轴、数据点符号被坐标轴裁切，低值区像素读数不确定度大（~1–2 px 即 3–6 mg/kg），因此阈值判定仅针对 PFFE/PFFC/PFFE+HA/PFFC+HA 处理；CK 的 PAC 交叉核对偏差 <1 pp。',
        'pass_threshold_pp': 1.5,
        'passed': bool(pac.loc[pac.included_in_qc, 'abs_diff_pp'].max() < 1.5),
    },
    'p_fractions_closure': {
        'sum_min': round(float(wide.sum_pct.min()), 2),
        'sum_max': round(float(wide.sum_pct.max()), 2),
        'max_abs_dev_from_100': round(float((wide.sum_pct - 100).abs().max()), 2),
        'pass_threshold_pp': 1.0,
        'passed': bool((wide.sum_pct - 100).abs().max() < 1.0),
        'action': 'normalized to 100% (active_norm/slowly_norm/stable_norm) for across-treatment comparison',
    },
    'cumulative_migration_means': {
        k: round(float(cm[cm.treatment == k]['mean'].mean()), 2) for k in ['PFFE', 'PFFE+HA', 'PFFC', 'PFFC+HA']
    },
    'thesis_reported_means': {'PFFE': 1.6, 'PFFE+HA': 2.4, 'PFFC': 5.1, 'PFFC+HA': 6.4},
}
# make dict serializable
qc['pac_validation']['max_abs_diff_row_included'] = {k: (float(v) if isinstance(v, (np.floating, float)) else v)
                                            for k, v in qc['pac_validation']['max_abs_diff_row_included'].items()}
json.dump(qc, open(os.path.join(ROOT, 'data', 'processed', 'preprocess_qc.json'), 'w'), ensure_ascii=False, indent=2)

print(json.dumps(qc, ensure_ascii=False, indent=2))
print('\nPAC validation table:')
print(pac[['group', 'treatment', 'time_day', 'total_p_g_kg', 'olsen_p_mg_kg', 'pac_calc', 'pac_digitized', 'diff_pp']].round(2).to_string(index=False))
print('\nP fractions wide:')
print(wide.round(2).to_string(index=False))
print('\nDerived indicators:')
print(derived.to_string(index=False))