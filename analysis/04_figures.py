#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
04_figures.py
=============
基于数字化数据重新绘制复现图表（非原文截图），输出至 outputs/figures/。
所有图为 220 dpi PNG，供报告与网页引用。
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROC = os.path.join(ROOT, 'data', 'processed')
TAB = os.path.join(ROOT, 'outputs', 'tables')
FIG = os.path.join(ROOT, 'outputs', 'figures')
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.linewidth': 0.9, 'axes.titlesize': 10, 'axes.titleweight': 'bold', 'axes.labelsize': 9,
    'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5, 'legend.fontsize': 8, 'legend.frameon': False,
    'figure.dpi': 220, 'savefig.bbox': 'tight', 'savefig.facecolor': 'white',
})
COL = {'CK': '#595959', 'base': '#815FA9', 'HA': '#48B348'}
FILL = {'CK': '#FD C8 97'.replace(' ', ''), 'base': '#9D7FC0', 'HA': '#48B348'}
BAR_FILL = {'CK': (253/255, 200/255, 151/255), 'base': (194/255, 178/255, 214/255), 'HA': (157/255, 215/255, 157/255)}

tidy = pd.read_csv(os.path.join(PROC, 'tidy_measurements.csv'))
pac = pd.read_csv(os.path.join(PROC, 'pac_validation.csv'))
wide = pd.read_csv(os.path.join(PROC, 'p_fractions_wide.csv'))
radius = pd.read_csv(os.path.join(TAB, 'spatial_enriched_radius.csv'))
DAYS = [15, 45, 90]


def series(df, var, grp, trt):
    s = df[(df.variable == var) & (df.group == grp) & (df.treatment == trt)].sort_values('time_day')
    return s['mean'].values, s['se'].fillna(0).values


def line_panel(ax, df, var, grp, trts, title, ylab, colors=None):
    x = np.arange(len(DAYS))
    offs = np.linspace(-0.12, 0.12, len(trts)) if len(trts) > 1 else [0]
    for trt, off in zip(trts, offs):
        m, se = series(df, var, grp, trt)
        lab = trt if trt == 'CK' else (trt + ' (edge)' if grp == 'edge' and trt == 'PFFE+HA' else trt)
        label = {'CK': 'CK'}.get(trt, trt)
        c = (colors or {}).get(trt, COL['CK'] if trt == 'CK' else (COL['base'] if '+HA' not in trt else COL['HA']))
        ax.errorbar(x + off, m, yerr=se, fmt='o-', color=c, capsize=2.5, lw=1.3, ms=5, label=label,
                    markerfacecolor='white' if trt == 'CK' else c, markeredgewidth=1.2)
    ax.set_xticks(x); ax.set_xticklabels([f'{d} day' for d in DAYS])
    ax.set_title(title, loc='left'); ax.set_ylabel(ylab); ax.set_xlabel('')


# ---------------------------------------------------------------- Fig repro 1: Total P + cumulative migration
fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.4))
line_panel(axes[0, 0], tidy, 'total_p', 'edge', ['CK', 'PFFE', 'PFFE+HA'], '(a) Edge fertosphere — Total P', 'Total P (g kg$^{-1}$)')
line_panel(axes[0, 1], tidy, 'total_p', 'center', ['CK', 'PFFC', 'PFFC+HA'], '(b) Center fertosphere — Total P', 'Total P (g kg$^{-1}$)')
line_panel(axes[1, 0], tidy, 'cumulative_migration', 'edge', ['PFFE', 'PFFE+HA'], '(c) Edge — Cumulative P migration', 'Cumulative migration (%)')
line_panel(axes[1, 1], tidy, 'cumulative_migration', 'center', ['PFFC', 'PFFC+HA'], '(d) Center — Cumulative P migration', 'Cumulative migration (%)')
for ax in axes.flat:
    ax.legend(loc='best')
fig.suptitle('Reproduction of Fig. 3 — Total P and cumulative P migration in the fertosphere', fontsize=11, fontweight='bold', y=1.01)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'repro_01_totalP_migration.png'))
plt.close(fig)

# ---------------------------------------------------------------- Fig repro 2: Olsen-P + PAC
fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.4))
line_panel(axes[0, 0], tidy, 'olsen_p', 'edge', ['CK', 'PFFE', 'PFFE+HA'], '(a) Edge — Olsen-P', 'Olsen-P (mg kg$^{-1}$)')
line_panel(axes[0, 1], tidy, 'olsen_p', 'center', ['CK', 'PFFC', 'PFFC+HA'], '(b) Center — Olsen-P', 'Olsen-P (mg kg$^{-1}$)')
for ax, grp, trts, title in [(axes[1, 0], 'edge', ['CK', 'PFFE', 'PFFE+HA'], '(c) Edge — PAC (computed)'),
                              (axes[1, 1], 'center', ['CK', 'PFFC', 'PFFC+HA'], '(d) Center — PAC (computed)')]:
    pac_plot = pac.assign(variable='pac', mean=pac['pac_calc'],
                          se=pac['pac_calc'] * np.sqrt((pac['olsen_p_se'] / pac['olsen_p_mg_kg']) ** 2 +
                                                       (pac['total_p_se'] / pac['total_p_g_kg']) ** 2))
    line_panel(ax, pac_plot, 'pac', grp, trts, title, 'PAC (%)')
    # overlay digitized PAC panel (open diamonds)
    for trt, off in zip(trts, np.linspace(-0.12, 0.12, 3)):
        s = pac[(pac.group == grp) & (pac.treatment == trt)].sort_values('time_day')
        ax.scatter(np.arange(3) + off, s['pac_digitized'], marker='D', s=16, facecolors='none',
                   edgecolors=COL['CK'] if trt == 'CK' else (COL['base'] if '+HA' not in trt else COL['HA']),
                   linewidths=0.9, zorder=5, label='digitized Fig.4(c/d)' if trt == trts[0] else None)
    ax.legend(loc='best')
fig.suptitle('Reproduction of Fig. 4 — Olsen-P and phosphorus activation coefficient (PAC)', fontsize=11, fontweight='bold', y=1.01)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'repro_02_olsen_pac.png'))
plt.close(fig)

# ---------------------------------------------------------------- Fig repro 3: P fractions stacked bars
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.3), sharey=True)
for ax, grp, base, title in [(axes[0], 'PFFE', 'PFFE', '(a) Edge fertosphere'), (axes[1], 'PFFC', 'PFFC', '(b) Center fertosphere')]:
    trts = ['CK', base, base + '+HA']
    labels, xs = [], []
    pos = 0
    for i, d in enumerate(DAYS):
        for trt in trts:
            r = wide[(wide.group == grp) & (wide.treatment == trt) & (wide.time_day == d)].iloc[0]
            bottom = 0
            for frac, col in [('active_norm', (253/255, 200/255, 151/255)),
                              ('slowly_norm', (157/255, 215/255, 157/255)),
                              ('stable_norm', (194/255, 178/255, 214/255))]:
                v = r[frac]
                ax.bar(pos, v, bottom=bottom, width=0.82, color=col, edgecolor='black', linewidth=0.5)
                if frac == 'active_norm' and v > 8:
                    ax.text(pos, v / 2, f'{v:.0f}%', ha='center', va='center', fontsize=6.8)
                if frac == 'stable_norm':
                    ax.text(pos, bottom + v / 2, f'{v:.0f}%', ha='center', va='center', fontsize=6.8)
                bottom += v
            labels.append('CK' if trt == 'CK' else ('+HA' if '+HA' in trt else '−HA'))
            xs.append(pos); pos += 1
        ax.text(i * 3.6 + 1, -0.13, f'{d} day', ha='center', va='top', fontsize=8.5, fontweight='bold',
                transform=ax.get_xaxis_transform())
        pos += 0.6
    ax.set_xticks(xs); ax.set_xticklabels(labels, fontsize=6.8)
    ax.tick_params(axis='x', pad=1.5, length=2)
    ax.set_title(title, loc='left'); ax.set_ylim(0, 105)
    ax.set_xlim(-0.7, pos - 0.5)
axes[0].set_ylabel('Proportion of total P (%)')
handles = [Patch(facecolor=(253/255, 200/255, 151/255), edgecolor='k', label='Active P (H$_2$O-P$_i$ + NaHCO$_3$-P$_i$/P$_o$)'),
           Patch(facecolor=(157/255, 215/255, 157/255), edgecolor='k', label='Slowly available P (NaOH-P$_i$/P$_o$)'),
           Patch(facecolor=(194/255, 178/255, 214/255), edgecolor='k', label='Stable P (HCl-P$_i$ + Residual-P$_i$)')]
fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False, fontsize=7.6, bbox_to_anchor=(0.5, -0.055),
           handlelength=1.4, columnspacing=1.2)
fig.suptitle('Reproduction of Fig. 5 — Phosphorus fractions in the fertosphere soil', fontsize=11, fontweight='bold', y=1.01)
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(os.path.join(FIG, 'repro_03_p_fractions.png'))
plt.close(fig)

# ---------------------------------------------------------------- Fig repro 4: MBC/MBP ratio
fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.6), sharey=True)
for ax, grp, base, title in [(axes[0], 'PFFE', 'PFFE', '(a) Edge fertosphere'), (axes[1], 'PFFC', 'PFFC', '(b) Center fertosphere')]:
    trts = ['CK', base, base + '+HA']
    w = 0.26
    for j, trt in enumerate(trts):
        s = tidy[(tidy.variable == 'mbc_mbp_ratio') & (tidy.group == grp) & (tidy.treatment == trt)].sort_values('time_day')
        c = COL['CK'] if trt == 'CK' else (COL['base'] if '+HA' not in trt else COL['HA'])
        ax.bar(np.arange(3) + (j - 1) * w, s['mean'], width=w, yerr=s['se'], capsize=2.5,
               color=c, edgecolor='black', linewidth=0.5, label=trt)
    ax.set_xticks(np.arange(3)); ax.set_xticklabels([f'{d} day' for d in DAYS])
    ax.set_title(title, loc='left'); ax.legend(loc='upper right', ncol=1)
axes[0].set_ylabel('MBC/MBP ratio')
fig.suptitle('Reproduction of Fig. 6 — Soil microbial biomass C:P ratio (MBC/MBP)', fontsize=11, fontweight='bold', y=1.02)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'repro_04_mbc_mbp.png'))
plt.close(fig)

# ---------------------------------------------------------------- Fig repro 5/6: spatial
def spatial_fig(var, fname, title, ylab):
    fig, axes = plt.subplots(2, 3, figsize=(11.2, 5.6), sharex=True, sharey=True)
    for r, (grp, base) in enumerate([('PFFE', 'PFFE'), ('PFFC', 'PFFC')]):
        for c, d in enumerate(DAYS):
            ax = axes[r, c]
            sub = tidy[(tidy.variable == var) & (tidy.group == grp) & (tidy.time_day == d)]
            trts = ['CK', base, base + '+HA']
            xs = np.arange(1, 9); w = 0.27
            for j, trt in enumerate(trts):
                s = sub[sub.treatment == trt].sort_values('distance_mm')
                col = COL['CK'] if trt == 'CK' else (COL['base'] if '+HA' not in trt else COL['HA'])
                ax.bar(xs + (j - 1) * w, s['mean'], width=w, yerr=s['se'], capsize=1.5, color=col,
                       edgecolor='black', linewidth=0.4, label=trt, error_kw={'lw': 0.7})
            rad = radius[(radius.variable == var) & (radius.group == grp) & (radius.time_day == d)]
            rt = rad[rad.treatment == base + '+HA']['enriched_radius_mm'].iloc[0]
            rb = rad[rad.treatment == base]['enriched_radius_mm'].iloc[0]
            ax.set_title(f'{"Edge" if grp=="PFFE" else "Center"} · day {d}   |  R$_{{HA}}$={rt} mm, R$_{{base}}$={rb} mm', loc='left', fontsize=8.5)
            ax.set_xticks(xs); ax.set_xticklabels([str(i) for i in range(1, 9)])
            if r == 1:
                ax.set_xlabel('Distance from fertosphere interface (mm)')
            if c == 0:
                ax.set_ylabel(ylab)
            if r == 0 and c == 0:
                ax.legend(loc='upper right', fontsize=7)
    fig.suptitle(title, fontsize=11, fontweight='bold', y=1.01)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname))
    plt.close(fig)

spatial_fig('olsen_p_spatial', 'repro_05_spatial_olsen.png', 'Reproduction of Fig. 7 — Spatial Olsen-P around the fertosphere', 'Olsen-P (mg kg$^{-1}$)')
spatial_fig('tp_spatial', 'repro_06_spatial_tp.png', 'Reproduction of Fig. 7 — Spatial total P around the fertosphere', 'Total P (mg kg$^{-1}$)')

# ---------------------------------------------------------------- Fig repro 7: PAC validation parity
fig, ax = plt.subplots(figsize=(4.4, 4.2))
inc = pac[pac.treatment != 'CK']; ck = pac[pac.treatment == 'CK']
ax.scatter(inc['pac_digitized'], inc['pac_calc'], s=36, color='#2C6E9B', edgecolor='white', linewidth=0.6, label='PFFE/PFFC ± HA (n=12)', zorder=3)
ax.scatter(ck['pac_digitized'], ck['pac_calc'], s=36, color='#D9822B', marker='^', edgecolor='white', linewidth=0.6, label='CK (near axis, n=6)', zorder=3)
lim = [0, max(pac['pac_calc'].max(), pac['pac_digitized'].max()) * 1.08]
ax.plot(lim, lim, '--', color='#888', lw=1, label='1:1 line')
for _, r in inc.iterrows():
    if abs(r['diff_pp']) > 0.4:
        ax.annotate(f"{r['treatment']} d{r['time_day']}", (r['pac_digitized'], r['pac_calc']), textcoords='offset points', xytext=(-6, 8), fontsize=6.5, color='#333')
mae = inc['abs_diff_pp'].mean(); mx = inc['abs_diff_pp'].max()
ax.set_xlim(lim); ax.set_ylim(lim); ax.set_xlabel('PAC digitized directly from Fig. 4(c,d) (%)'); ax.set_ylabel('PAC computed = Olsen-P / (TP×1000) × 100 (%)')
ax.set_title(f'Cross-validation of PAC\nMAE={mae:.2f} pp, max={mx:.2f} pp (treatments)', loc='left', fontsize=9.5)
ax.legend(loc='upper left', fontsize=7)
ax.set_aspect('equal')
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'repro_07_pac_validation.png'))
plt.close(fig)

print('[OK] figures written to', FIG)
for f in sorted(os.listdir(FIG)):
    print('  ', f)