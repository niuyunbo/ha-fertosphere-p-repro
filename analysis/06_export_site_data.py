#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
06_export_site_data.py
======================
将分析结果导出为 GitHub Pages 站点所需的静态 JSON 与图片资源（docs/assets/）。
站点自包含：不依赖任何外部 CDN。
"""
import os, json, shutil, math
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROC = os.path.join(ROOT, 'data', 'processed')
TAB = os.path.join(ROOT, 'outputs', 'tables')
FIG = os.path.join(ROOT, 'outputs', 'figures')
DOCS = os.path.join(ROOT, 'docs')
DDATA = os.path.join(DOCS, 'assets', 'data')
DFIG = os.path.join(DOCS, 'assets', 'figures')
DSRC = os.path.join(DOCS, 'assets', 'source')
for d in (DDATA, DFIG, DSRC):
    os.makedirs(d, exist_ok=True)

tidy = pd.read_csv(os.path.join(PROC, 'tidy_measurements.csv'))
pac = pd.read_csv(os.path.join(PROC, 'pac_validation.csv'))
wide = pd.read_csv(os.path.join(PROC, 'p_fractions_wide.csv'))
derived = pd.read_csv(os.path.join(PROC, 'derived_indicators.csv'))
anova = pd.read_csv(os.path.join(TAB, 'anova_reconstructed.csv'))
radius = pd.read_csv(os.path.join(TAB, 'spatial_enriched_radius.csv'))
claims = pd.read_csv(os.path.join(TAB, 'claim_verification.csv'))
qc = pd.read_csv(os.path.join(TAB, 'qc_checks.csv'))
res = json.load(open(os.path.join(ROOT, 'outputs', 'results.json')))

DAYS = [15, 45, 90]


def clean(o):
    """Recursively replace NaN/NaT with None so exported JSON is strict-valid."""
    if isinstance(o, float):
        return None if (math.isnan(o) or math.isinf(o)) else o
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating,)):
        return clean(float(o))
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def dump(obj, name):
    with open(os.path.join(DDATA, name), 'w', encoding='utf-8') as f:
        json.dump(clean(obj), f, ensure_ascii=False, allow_nan=False)


def line_block(var, groups):
    out = {}
    for grp in groups:
        out[grp] = {}
        for trt in sorted(tidy[(tidy.variable == var) & (tidy.group == grp)]['treatment'].unique()):
            s = tidy[(tidy.variable == var) & (tidy.group == grp) & (tidy.treatment == trt)].sort_values('time_day')
            out[grp][trt] = {'mean': [float(x) for x in s['mean']], 'se': [float(x) for x in s['se'].fillna(0)]}
    return out


charts = {'days': DAYS}
charts['total_p'] = line_block('total_p', ['edge', 'center'])
charts['cumulative_migration'] = line_block('cumulative_migration', ['edge', 'center'])
charts['olsen_p'] = line_block('olsen_p', ['edge', 'center'])
charts['mbc_mbp_ratio'] = line_block('mbc_mbp_ratio', ['PFFE', 'PFFC'])

# PAC block: computed with propagated SE + digitized values
charts['pac'] = {}
for grp in ['edge', 'center']:
    charts['pac'][grp] = {}
    sub = pac[pac.group == grp]
    for trt in ['CK', 'PFFE' if grp == 'edge' else 'PFFC', ('PFFE' if grp == 'edge' else 'PFFC') + '+HA']:
        s = sub[sub.treatment == trt].sort_values('time_day')
        se = s['pac_calc'] * np.sqrt((s['olsen_p_se'] / s['olsen_p_mg_kg']) ** 2 + (s['total_p_se'] / s['total_p_g_kg']) ** 2)
        charts['pac'][grp][trt] = {'mean': [round(float(x), 3) for x in s['pac_calc']],
                                   'se': [round(float(x), 3) for x in se.fillna(0)],
                                   'digitized': [round(float(x), 3) for x in s['pac_digitized']]}

# P fractions
pf = []
for _, r in wide.iterrows():
    pf.append(dict(group=r['group'], treatment=r['treatment'], day=int(r['time_day']),
                   active=round(float(r['active_norm']), 2), slowly=round(float(r['slowly_norm']), 2),
                   stable=round(float(r['stable_norm']), 2),
                   active_raw=round(float(r['active_pct']), 2), slowly_raw=round(float(r['slowly_pct']), 2),
                   stable_raw=round(float(r['stable_pct']), 2)))
charts['p_fractions'] = pf

# Spatial
charts['spatial'] = {}
for var in ['olsen_p_spatial', 'tp_spatial']:
    charts['spatial'][var] = {}
    for grp in ['PFFE', 'PFFC']:
        charts['spatial'][var][grp] = {}
        for day in DAYS:
            charts['spatial'][var][grp][str(day)] = {}
            sub = tidy[(tidy.variable == var) & (tidy.group == grp) & (tidy.time_day == day)]
            for trt in sorted(sub.treatment.unique()):
                s = sub[sub.treatment == trt].sort_values('distance_mm')
                charts['spatial'][var][grp][str(day)][trt] = {
                    'mean': [round(float(x), 3) for x in s['mean']],
                    'se': [round(float(x), 3) for x in s['se'].fillna(0)]}
# radius lookup
rad = {}
for _, r in radius.iterrows():
    rad.setdefault(r['variable'], {}).setdefault(r['group'], {}).setdefault(str(int(r['time_day'])), {})[r['treatment']] = int(r['enriched_radius_mm'])
charts['radius'] = rad

charts['pac_validation'] = pac[['group', 'treatment', 'time_day', 'total_p_g_kg', 'olsen_p_mg_kg', 'pac_calc',
                                'pac_digitized', 'diff_pp', 'included_in_qc']].round(3).to_dict(orient='records')
charts['derived'] = derived.round(3).to_dict(orient='records')

dump(charts, 'charts.json')

# Tables as JSON
dump(json.loads(anova.where(pd.notna(anova), None).to_json(orient='records')), 'anova.json')
claims_out = []
for _, r in claims.iterrows():
    claims_out.append({k: (None if pd.isna(v) else v) for k, v in r.items()})
dump(claims_out, 'claims.json')
qc_out = []
for _, r in qc.iterrows():
    qc_out.append({k: (bool(v) if k == 'passed' else (None if pd.isna(v) else v)) for k, v in r.items()})
dump(qc_out, 'qc.json')

meta = {
    'site_title': '腐殖酸如何提升磷肥肥际的磷素有效性？——核心图表复现与交互可视化',
    'thesis': {'title': '腐殖酸对磷肥肥际中心/边缘磷素有效性的影响', 'author': '牛韵博', 'advisor': '景建元',
               'institution': '安徽农业大学', 'year': 2026, 'type': '本科毕业论文（设计）'},
    'n_digitized': int(len(tidy)),
    'n_source_figures': 10,
    'n_repro_figures': 7,
    'n_claims': len(claims_out),
    'qc_n': len(qc_out),
    'qc_passed': int(sum(1 for q in qc_out if q['passed'])),
    'repo_name': 'ha-fertosphere-p-repro',
    'generated': '2026-12-19',
}
dump(meta, 'meta.json')

# copy figures
for f in os.listdir(FIG):
    if f.endswith('.png'):
        shutil.copy(os.path.join(FIG, f), os.path.join(DFIG, f))
src_map = {
    'fig3_TotalP_AB.png': 'source_fig3_totalP.png',
    'fig3_cumulative_migration.png': 'source_fig3_migration.png',
    'fig4_OlsenP_PAC.png': 'source_fig4_olsen_pac.png',
    'fig5_P_fractions_edge.png': 'source_fig5_edge.png',
    'fig5_P_fractions_center.png': 'source_fig5_center.png',
    'fig6_MBC_MBP_ratio.png': 'source_fig6_mbc_mbp.png',
    'fig7_OlsenP_spatial_edge.png': 'source_fig7_olsen_edge.png',
    'fig7_OlsenP_spatial_center.png': 'source_fig7_olsen_center.png',
    'fig7_TP_spatial_edge.png': 'source_fig7_tp_edge.png',
    'fig7_TP_spatial_center.png': 'source_fig7_tp_center.png',
}
for s, d in src_map.items():
    shutil.copy(os.path.join(ROOT, 'data', 'raw', 'thesis_figures', s), os.path.join(DSRC, d))

print('[OK] site data exported to', DDATA)
print('   ', sorted(os.listdir(DDATA)))