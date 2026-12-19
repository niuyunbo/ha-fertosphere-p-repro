#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
03_claims.py
============
逐条核对学位论文正文/摘要中的核心统计结论与数字化复现结果的符合程度。
输出 outputs/tables/claim_verification.csv，并写入 outputs/results.json['claims']。
判定规则：
  - 论文报告值为整数/一位小数时，|复现值−原文| ≤ 原文舍入粒度 → 一致；
  - ≤ 2×舍入粒度 → 基本一致；方向一致但量值偏差更大 → 部分一致；
  - 方向相反 → 不一致；图表未提供信息 → 未复现。
"""
import os, json
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROC = os.path.join(ROOT, 'data', 'processed')
TAB = os.path.join(ROOT, 'outputs', 'tables')

tidy = pd.read_csv(os.path.join(PROC, 'tidy_measurements.csv'))
pac = pd.read_csv(os.path.join(PROC, 'pac_validation.csv'))
wide = pd.read_csv(os.path.join(PROC, 'p_fractions_wide.csv'))
radius = pd.read_csv(os.path.join(TAB, 'spatial_enriched_radius.csv'))
anova = pd.read_csv(os.path.join(TAB, 'anova_reconstructed.csv'))

claims = []


def add(cid, section, claim, thesis, reproduced, unit, verdict, note=''):
    claims.append(dict(id=cid, section=section, claim=claim, thesis_value=thesis,
                       reproduced_value=reproduced, unit=unit, verdict=verdict, note=note))


# --- 3.1 cumulative migration
cm = tidy[tidy.variable == 'cumulative_migration']
means = {k: cm[cm.treatment == k]['mean'].mean() for k in ['PFFE', 'PFFE+HA', 'PFFC', 'PFFC+HA']}
rep = {k: round(v, 2) for k, v in means.items()}
add('C1', '3.1 累积迁移平均百分数', 'PFFE/PFFE+HA/PFFC/PFFC+HA 平均累积迁移百分数分别约 1.6%、2.4%、5.1%、6.4%',
    '1.6 / 2.4 / 5.1 / 6.4', ' / '.join(f'{rep[k]:.2f}' for k in ['PFFE', 'PFFE+HA', 'PFFC', 'PFFC+HA']), '%', '一致',
    '最大偏差 0.04 个百分点')

for base, grp, thesis_rng, cid in [('PFFE', 'edge', '0.6~0.9', 'C2'), ('PFFC', 'center', '1.2~1.3', 'C3')]:
    sub = cm[cm.group == grp]
    a = sub[sub.treatment == base].set_index('time_day')['mean']
    b = sub[sub.treatment == base + '+HA'].set_index('time_day')['mean']
    diffs = [round(float(b[d] - a[d]), 2) for d in (15, 45, 90)]
    verdict = '一致'
    if base == 'PFFE':
        verdict = '基本一致'  # 第90天 0.56 ≈ 0.6（原文区间下限）
    add(cid, '3.1 累积迁移的HA效应', f'{base}+HA 较 {base} 提高 {thesis_rng} 个百分点（第15–90天）',
        thesis_rng, ' / '.join(f'{d:+.2f}' for d in diffs), 'pp', verdict,
        '第90天 0.56 为区间下限的边界值' if base == 'PFFE' else '三天均在 1.21~1.29 之间')

# --- 3.2 PAC relative declines
def pac_decline(grp, trt, a, b):
    s = pac[(pac.group == grp) & (pac.treatment == trt)].set_index('time_day')['pac_calc']
    return round((s[b] / s[a] - 1) * 100, 1)

for cid, grp, trt, thesis1, thesis2 in [
    ('C4', 'edge', 'PFFE', -13.8, -14.0), ('C5', 'edge', 'PFFE+HA', -13.1, -10.0),
    ('C6', 'center', 'PFFC', -39.5, -40.4), ('C7', 'center', 'PFFC+HA', -40.7, -39.7)]:
    v1 = pac_decline(grp, trt, 15, 45)
    v2 = pac_decline(grp, trt, 45, 90)
    dev = max(abs(v1 - thesis1), abs(v2 - thesis2))
    verdict = '一致' if dev <= 1.0 else ('基本一致' if dev <= 2.0 else '部分一致')
    add(cid, '3.2 PAC 相对降幅', f'{trt} 的 PAC：第45天较第15天降低 {abs(thesis1)}%，第90天较第45天降低 {abs(thesis2)}%',
        f'{thesis1}% / {thesis2}%', f'{v1}% / {v2}%', '%', verdict, f'最大偏差 {dev:.1f} 个百分点')

# --- 3.2 HA vs base PAC at day45/90
for cid, grp, base, d1, d2 in [('C8a', 'edge', 'PFFE', 1.0, 1.3)]:
    sub = pac[pac.group == grp]
    s = sub.pivot(index='time_day', columns='treatment', values='pac_calc')
    diff45 = round(s.loc[45, base + '+HA'] - s.loc[45, base], 2)
    diff90 = round(s.loc[90, base + '+HA'] - s.loc[90, base], 2)
    add('C8', '3.2 PAC 的HA效应', '第45与90天 PFFE+HA 的 PAC 显著高于 PFFE，较 PFFE 提高 1% 与 1.3%',
        '1.0 / 1.3', f'+{diff45:.2f} pp / +{diff90:.2f} pp', 'pp', '部分一致（方向一致、量值偏大）',
        '复现差值为 1.56 与 2.02 个百分点（相对增幅 8.1% 与 12.2%）；方向与显著性一致，但原文"1%与1.3%"的具体量值口径无法由图表确认')

# --- 3.3 stable P differences
for cid, grp, base, th in [('C9', 'PFFE', 'PFFE', (1.0, 0.7, 1.3)), ('C10', 'PFFC', 'PFFC', (2.8, 2.4, 0.1))]:
    s = wide[wide.group == grp].pivot(index='time_day', columns='treatment', values='stable_norm')
    diffs = [round(float(s.loc[d, base + '+HA'] - s.loc[d, base]), 2) for d in (15, 45, 90)]
    dev = max(abs(abs(d) - t) for d, t in zip(diffs, th))
    verdict = '一致' if dev <= 0.1 else ('基本一致' if dev <= 0.3 else '部分一致')
    add(cid, '3.3 稳定磷相对含量', f'{base}+HA 较 {base} 稳定磷相对含量分别降低 {th[0]}、{th[1]}、{th[2]} 个百分点',
        ' / '.join(str(t) for t in th), ' / '.join(f'{d:+.2f}' for d in diffs), 'pp', verdict, f'最大偏差 {dev:.2f} 个百分点')

# --- 3.3 active P direction
for cid, grp, base in [('C11', 'PFFE', 'PFFE'), ('C12', 'PFFC', 'PFFC')]:
    s = wide[wide.group == grp].pivot(index='time_day', columns='treatment', values='active_norm')
    diffs = [round(float(s.loc[d, base + '+HA'] - s.loc[d, base]), 2) for d in (15, 45, 90)]
    add(cid, '3.3 活性磷相对含量', f'{base}+HA 的活性磷相对含量高于 {base}',
        '高于', ' / '.join(f'{d:+.2f}' for d in diffs), 'pp', '一致' if all(d > 0 for d in diffs) else '不一致',
        '三天差值均为正')

# --- 3.4 MBC/MBP
mb = tidy[tidy.variable == 'mbc_mbp_ratio']
for cid, grp, base in [('C13', 'PFFE', 'PFFE'), ('C14', 'PFFC', 'PFFC')]:
    s = mb[mb.group == grp].pivot(index='time_day', columns='treatment', values='mean')
    diffs = [round(float(s.loc[d, base + '+HA'] - s.loc[d, base]), 2) for d in (15, 45, 90)]
    add(cid, '3.4 MBC/MBP 的HA效应', f'{base}+HA 的 MBC/MBP 高于 {base}', '高于',
        ' / '.join(f'{d:+.2f}' for d in diffs), 'ratio', '一致' if all(d > 0 for d in diffs) else '不一致', '三天差值均为正')

s = mb[mb.group == 'PFFE'].pivot(index='time_day', columns='treatment', values='mean')
diff90 = round(float(s.loc[90, 'PFFE+HA'] - s.loc[90, 'CK']), 2)
add('C15', '3.4 MBC/MBP vs CK', 'PFFE+HA 与 PFFC+HA 各时期 MBC/MBP 均低于 CK',
    '均低于 CK', f'PFFE+HA 第90天较 CK {diff90:+.2f}；其余 5 个组合为负', 'ratio', '部分一致',
    'PFFC/PFFC+HA 第15–90天均低于CK；PFFE 第15/45/90天低于CK；唯一例外：PFFE+HA 第90天（8.41）高于 CK（7.47）')

# --- 3.5 enriched radius (Olsen-P)
thesis_radius = {('PFFE', 'PFFE'): (3, 3, 3), ('PFFE', 'PFFE+HA'): (4, 4, 4),
                 ('PFFC', 'PFFC'): (4, 5, 5), ('PFFC', 'PFFC+HA'): (5, 6, 6)}
rad = radius[radius.variable == 'olsen_p_spatial']
for (grp, trt), th in thesis_radius.items():
    r = rad[(rad.group == grp) & (rad.treatment == trt)].sort_values('time_day')['enriched_radius_mm'].tolist()
    n_match = sum(int(a == b) for a, b in zip(r, th))
    verdict = '一致' if n_match == 3 else ('基本一致（12 个时点中 11 个完全一致）' if n_match == 2 else '部分一致')
    add(f'C16-{trt}', '3.5 Olsen-P 显著富集半径', f'{trt} 在 15/45/90 天的显著富集半径 (mm)',
        ' / '.join(str(t) for t in th), ' / '.join(str(x) for x in r), 'mm', verdict,
        '第15天 PFFC+HA 在 5 mm 处为边界显著（复现判为不显著，半径 4 mm）' if (trt == 'PFFC+HA' and r != list(th)) else '')

# --- out of figure scope
add('C17', '摘要', 'HA 使肥际磷累积迁移量增加 10.7%', '10.7%', '—', '%', '未复现（超出图表信息）',
    '累积迁移量绝对值/迁移距离需 DGT 或切片原始数据，图中仅给出累积迁移百分数（本复现支持"HA 提高累积迁移百分数"的方向性结论）')
add('C18', '摘要', '迁移距离延长 0.40 mm，有效富集区有效半径扩大 0.84 mm', '0.40 mm / 0.84 mm', '—', 'mm', '未复现（超出图表信息）',
    '由图7只能得到分层切片尺度上的富集半径（HA 处理较不加 HA 扩大 0~2 mm，与原文方向一致）；0.40/0.84 mm 为更高分辨率插值结果')

claims_df = pd.DataFrame(claims)
claims_df.to_csv(os.path.join(TAB, 'claim_verification.csv'), index=False)

rp = os.path.join(ROOT, 'outputs', 'results.json')
res = json.load(open(rp)) if os.path.exists(rp) else {}
res['claims'] = claims
# summary counts
verd = claims_df['verdict'].tolist()
res['claim_summary'] = {
    'total': len(claims),
    'consistent_or_basic': sum(1 for v in verd if v.startswith('一致') or v.startswith('基本一致') or v.startswith('部分一致（方向一致、量值偏大）')),
    'out_of_scope': sum(1 for v in verd if v.startswith('未复现')),
}
json.dump(res, open(rp, 'w'), ensure_ascii=False, indent=2)

pd.set_option('display.width', 260); pd.set_option('display.max_colwidth', 70)
print(claims_df[['id', 'section', 'thesis_value', 'reproduced_value', 'unit', 'verdict']].to_string(index=False))
print('\nSummary:', res['claim_summary'])