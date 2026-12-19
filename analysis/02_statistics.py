#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
02_statistics.py
================
（1）基于"均值 ± 标准误（n=3）"重建双因素方差分析（Time × Treatment）。
    原文未公开原始重复数据，仅公开图形（均值±SE）。对于平衡设计，总平方和可精确分解为
    组间平方和（由各格均值计算）与组内平方和（由各格 SD 重建，SD = SE×√n），
    因此可由汇总统计量重建完整 ANOVA 表（summary-data ANOVA）。
    结果用于核验原文图中标注的 P(Time)、P(Treatment)、P(Time×Treatment) 显著性方向。
（2）肥际周围土壤 Olsen-P / TP 空间显著性检验（Welch t，处理 vs 同距离 CK），
    并自动判定"显著富集半径"（从 1 mm 起连续显著的最大距离）。
（3）效应量：偏 eta²。
输出：outputs/tables/anova_reconstructed.csv, spatial_significance.csv,
      spatial_enriched_radius.csv, outputs/results.json（stats 部分）
"""
import os, json
import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TAB = os.path.join(ROOT, 'outputs', 'tables')
PROC = os.path.join(ROOT, 'data', 'processed')
os.makedirs(TAB, exist_ok=True)

tidy = pd.read_csv(os.path.join(PROC, 'tidy_measurements.csv'))
pac = pd.read_csv(os.path.join(PROC, 'pac_validation.csv'))
pac['variable'] = 'pac'
pac['mean'] = pac['pac_calc']
pac['se'] = np.nan  # PAC 的 SE 未单独数字化，重建 ANOVA 时用 Olsen/TP 传播近似（见下）
N = 3


def summary_anova(sub, label, var, grp, published_sig='all P<0.01'):
    """sub: columns treatment, time_day, mean, se"""
    sub = sub.dropna(subset=['mean', 'se']).copy()
    a_lev = sorted(sub['time_day'].unique())
    b_lev = sorted(sub['treatment'].unique())
    a, b = len(a_lev), len(b_lev)
    cell = sub.groupby(['time_day', 'treatment'])[['mean', 'se']].mean().reset_index()
    if len(cell) != a * b:
        return None
    gm = cell['mean'].mean()
    ma = cell.groupby('time_day')['mean'].mean()
    mb = cell.groupby('treatment')['mean'].mean()
    ss_a = b * N * ((ma - gm) ** 2).sum()
    ss_b = a * N * ((mb - gm) ** 2).sum()
    ss_ab = 0.0
    ss_err = 0.0
    for _, r in cell.iterrows():
        pred = ma[r['time_day']] + mb[r['treatment']] - gm
        ss_ab += N * (r['mean'] - pred) ** 2
        sd = r['se'] * np.sqrt(N)
        ss_err += (N - 1) * sd ** 2
    df_a, df_b, df_ab = a - 1, b - 1, (a - 1) * (b - 1)
    df_err = a * b * (N - 1)
    ms_err = ss_err / df_err if df_err > 0 else np.nan
    rows = []
    for name, ss, df in [('Time', ss_a, df_a), ('Treatment', ss_b, df_b),
                         ('Time×Treatment', ss_ab, df_ab), ('Residual(error)', ss_err, df_err)]:
        ms = ss / df if df > 0 else np.nan
        if name == 'Residual(error)':
            F = p = eta = np.nan
        else:
            F = ms / ms_err if ms_err and ms_err > 0 else np.inf
            p = float(stats.f.sf(F, df, df_err)) if np.isfinite(F) else 0.0
            eta = ss / (ss + ss_err) if (ss + ss_err) > 0 else np.nan
        rows.append(dict(dataset=label, variable=var, group=grp, source=name, df=df, SS=round(float(ss), 3),
                         MS=round(float(ms), 3) if np.isfinite(ms) else np.nan,
                         F=round(float(F), 2) if np.isfinite(F) else np.nan,
                         p=p if not np.isfinite(p) else float(f'{p:.3g}'),
                         partial_eta2=round(float(eta), 3) if np.isfinite(eta) else np.nan,
                         significant_0_01=bool(p < 0.01) if np.isfinite(p) else np.nan,
                         published_annotation=published_sig if name != 'Residual(error)' else ''))
    return rows


anova_rows = []
# total P / Olsen-P / PAC (Fig.3A-B, Fig.4A-D)
for var, label in [('total_p', 'Fig.3 Total P'), ('olsen_p', 'Fig.4 Olsen-P')]:
    d = tidy[tidy.variable == var]
    for grp in ['edge', 'center']:
        sub = d[d.group == grp][['treatment', 'time_day', 'mean', 'se']]
        anova_rows += summary_anova(sub, label, var, grp) or []
# cumulative migration (2 treatments only)
d = tidy[tidy.variable == 'cumulative_migration']
for grp in ['edge', 'center']:
    sub = d[d.group == grp][['treatment', 'time_day', 'mean', 'se']]
    anova_rows += summary_anova(sub, 'Fig.3 Cumulative migration', 'cumulative_migration', grp) or []
# MBC/MBP
d = tidy[tidy.variable == 'mbc_mbp_ratio']
for grp in ['PFFE', 'PFFC']:
    sub = d[d.group == grp].rename(columns={'group': 'panel'})[['treatment', 'time_day', 'mean', 'se']]
    anova_rows += summary_anova(sub, 'Fig.6 MBC/MBP ratio', 'mbc_mbp_ratio', grp) or []

# PAC: 传播近似 SE：PAC=Olsen/(TP*10) → rel_se = sqrt((se_O/O)^2+(se_T/T)^2)
p2 = pac.copy()
p2['se_pac'] = p2['pac_calc'] * np.sqrt((p2['olsen_p_se'] / p2['olsen_p_mg_kg']) ** 2 +
                                        (p2['total_p_se'] / p2['total_p_g_kg']) ** 2)
for grp in ['edge', 'center']:
    sub = p2[p2.group == grp][['treatment', 'time_day']].copy()
    sub['mean'] = p2[p2.group == grp]['pac_calc'].values
    sub['se'] = p2[p2.group == grp]['se_pac'].values
    anova_rows += summary_anova(sub, 'Fig.4 PAC (computed)', 'pac_calc', grp) or []

anova = pd.DataFrame(anova_rows)
anova.to_csv(os.path.join(TAB, 'anova_reconstructed.csv'), index=False)

# ------------------------------------------------------------------ spatial significance
# 原文图7 在每个距离上对 CK / 不加HA / 加HA 三个处理做单因素方差分析并以 a/b/c 字母标注多重比较。
# 复现策略：同一 var×group×day×distance 下，由数字化 SE 换算 SD（SD=SE×√n, n=3），
# 计算合并误差 MSE（df=3×(3−1)=6），以 LSD 的 t 检验比较各处理与同距离 CK：
#   t = (mean_treat − mean_CK) / sqrt(2·MSE/n),  p = 2·t.sf(|t|, 6)
sp = tidy[tidy.variable.isin(['olsen_p_spatial', 'tp_spatial'])].copy()
sig_rows, radius_rows = [], []
for (var, grp, day), sub in sp.groupby(['variable', 'group', 'time_day']):
    base = grp
    distances = sorted(sub.distance_mm.unique())
    per_dist_sig = {}
    for d in distances:
        dd = sub[sub.distance_mm == d]
        sd_map = {r.treatment: max(float(r.se), 0) * np.sqrt(N) for _, r in dd.iterrows()}
        mse = float(np.mean([v ** 2 for v in sd_map.values()]))
        df_err = int(len(sd_map) * (N - 1))
        ckm = float(dd.loc[dd.treatment == 'CK', 'mean'].iloc[0])
        for trt in [base, base + '+HA']:
            r = dd[dd.treatment == trt].iloc[0]
            diff = float(r['mean']) - ckm
            se_diff = float(np.sqrt(2 * mse / N)) if mse > 0 else np.inf
            tstat = diff / se_diff if se_diff > 0 else np.inf
            p = float(2 * stats.t.sf(abs(tstat), df_err)) if np.isfinite(tstat) else 0.0
            sig = bool(p < 0.05 and diff > 0)
            per_dist_sig.setdefault(trt, []).append(sig)
            sig_rows.append(dict(variable=var, group=grp, time_day=int(day), treatment=trt,
                                 distance_mm=int(d), mean_treatment=round(float(r['mean']), 3),
                                 mean_CK=round(ckm, 3), diff=round(diff, 3), mse=round(mse, 3),
                                 se_diff=round(se_diff, 3), t=round(float(tstat), 2) if np.isfinite(tstat) else np.inf,
                                 p=p, significant=sig))
    for trt, flags in per_dist_sig.items():
        radius = 0
        for i, f in enumerate(flags):
            if f:
                radius = int(distances[i])
            else:
                break
        radius_rows.append(dict(variable=var, group=grp, time_day=int(day), treatment=trt,
                                enriched_radius_mm=radius))
sig_df = pd.DataFrame(sig_rows)
radius_df = pd.DataFrame(radius_rows)
sig_df.to_csv(os.path.join(TAB, 'spatial_significance.csv'), index=False)
radius_df.to_csv(os.path.join(TAB, 'spatial_enriched_radius.csv'), index=False)

# ------------------------------------------------------------------ save stats json
summary = {'anova': [], 'enriched_radius': []}
for _, r in anova.iterrows():
    if r['source'] == 'Residual(error)':
        continue
    summary['anova'].append({k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in r.items()})
summary['enriched_radius'] = radius_df.to_dict(orient='records')

# merge with existing results.json if present
rp = os.path.join(ROOT, 'outputs', 'results.json')
old = json.load(open(rp)) if os.path.exists(rp) else {}
old['stats'] = summary
old['meta'] = {'n_replicates': N, 'anova_method': 'summary-data two-way ANOVA reconstructed from digitized mean±SE (SD=SE×√n)',
               'spatial_test': 'Welch t test vs same-distance CK; CK SE from spatial SD across 8 distances / √3 (floor 0.05)'}
json.dump(old, open(rp, 'w'), ensure_ascii=False, indent=2)

pd.set_option('display.width', 250)
print('===== Reconstructed two-way ANOVA =====')
print(anova[anova.source != 'Residual(error)'][['dataset', 'group', 'source', 'df', 'F', 'p', 'partial_eta2', 'significant_0_01', 'published_annotation']].to_string(index=False))
print('\n===== Spatial enriched radius (mm) =====')
print(radius_df.pivot_table(index=['variable', 'group', 'treatment'], columns='time_day', values='enriched_radius_mm').to_string())