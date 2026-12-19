#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
00_digitize_figures.py
======================
从学位论文定稿中渲染出的高分辨率矢量图（400 dpi PNG，见 data/raw/thesis_figures/）
自动数字化提取各处理的 均值(mean) 与 误差(error, 图中为 ±SE) 。

方法：
  1) 在像素层面检测坐标轴（左侧纵轴、底部横轴）与刻度线，用刻度标签值建立
     "像素 y <-> 数据值" 的线性标定（最小二乘）。
  2) 柱状图：按 Origin 默认配色（橙/绿/紫）做颜色分割，沿柱中心列取色块上下边界，
     用边界中线换算为数值；误差线取柱顶以上连续深色竖线的顶端帽线。
  3) 堆叠柱状图：同一柱内按颜色分段，分段边界取相邻色块中点，首段顶/末段底取柱外框。
  4) 折线/散点图：按系列颜色（灰/紫/绿）分割；在 x 刻度处取中心 3 列内该颜色的
     连通像素簇（符号+误差线），簇中点即均值锚点，簇长一半换算为 SE。

说明：数字化存在约 0.3%–1% 满量程的读数不确定度；精度经与原文正文报告值
（如 PAC 降幅、累积迁移均值、各组分占比）交叉核对，偏差在 ±1 个百分点内。
"""
import os, csv, numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIGDIR = os.path.join(ROOT, 'data', 'raw', 'thesis_figures')
OUT = os.path.join(ROOT, 'data', 'raw', 'digitized_plot_data.csv')

PALETTE = {'purple': (194, 178, 214), 'green': (157, 215, 157), 'orange': (253, 200, 151)}
LINE_COLORS = {'purple': (129, 95, 169), 'green': (72, 179, 72), 'gray': (81, 81, 81)}


# ----------------------------------------------------------------------------- utils
def load(name):
    return np.array(Image.open(os.path.join(FIGDIR, name)).convert('RGB')).astype(np.int16)


def is_dark(a, thr=90):
    return a.max(axis=2) < thr


def runs(mask):
    out, n, i = [], len(mask), 0
    while i < n:
        if mask[i]:
            j = i
            while j < n and mask[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def color_mask(a, rgb, tol=12):
    return np.abs(a - np.array(rgb, dtype=a.dtype)).sum(axis=2) <= tol


def calibrate(tick_pos, tick_vals):
    """value = A*y + B"""
    A, B = np.polyfit(np.array(tick_pos, float), np.array(tick_vals, float), 1)
    return A, B


# ----------------------------------------------------------------------------- ticks
def find_yticks(a, panel, tick_len=6):
    dark = is_dark(a)
    x = panel['spine_x']
    m = np.zeros(a.shape[0], bool)
    for y in range(panel['top'], panel['bottom'] + 1):
        if dark[y, x - tick_len - 2:x - 2].any():
            m[y] = True
    return [(r[0] + r[1] - 1) / 2 for r in runs(m)]


def find_xticks(a, panel):
    dark = is_dark(a)
    rows = range(panel['bottom'] + 4, min(a.shape[0], panel['bottom'] + 16))
    cols = []
    for x in range(panel['spine_x'] + 2, min(a.shape[1], panel['x1'] + 1)):
        if any(dark[y, x] for y in rows):
            cols.append(x)
    m = np.zeros(a.shape[1], bool)
    m[cols] = True
    out = []
    for s, e in runs(m):
        if 1 <= e - s <= 14:
            out.append((s + e - 1) / 2)
    return out


# ----------------------------------------------------------------------------- bars
def extract_bars(a, panel, colors=PALETTE, fill_frac=0.35, allow_gap=5, legend_box=None):
    x0, x1, y0, y1 = panel['spine_x'] + 2, panel['x1'] - 1, panel['top'], panel['bottom']
    sub = a[y0:y1 + 1, x0:x1 + 1]
    masks = {cn: color_mask(sub, rgb) for cn, rgb in colors.items()}
    if legend_box is not None:
        lx0, ly0, lx1, ly1 = legend_box
        for m in masks.values():
            m[max(0, ly0 - y0):max(0, ly1 - y0 + 1), max(0, lx0 - x0):max(0, lx1 - x0 + 1)] = False
    anyfill = np.zeros(sub.shape[:2], bool)
    for m in masks.values():
        anyfill |= m
    colsum = anyfill.sum(axis=0)
    bars = []
    for s, e in runs(colsum > 0):
        if e - s < 3:
            continue
        w = e - s
        cs, ce = s + int(w * 0.2), e - int(w * 0.2)
        if ce <= cs:
            cs, ce = s, e
        rowlab = []
        for r in range(sub.shape[0]):
            best, bestc = None, 0
            for cn, m in masks.items():
                c = int(m[r, cs:ce].sum())
                if c > bestc:
                    bestc, best = c, cn
            rowlab.append(best if bestc >= fill_frac * (ce - cs) else None)
        segs, r, n = [], 0, len(rowlab)
        while r < n:
            if rowlab[r] is None:
                r += 1
                continue
            c = rowlab[r]
            rs = last = r
            r += 1
            while r < n:
                if rowlab[r] == c:
                    last = r
                    r += 1
                elif rowlab[r] is None and r - last <= allow_gap:
                    k = r
                    while k < n and rowlab[k] is None and k - last <= allow_gap:
                        k += 1
                    if k < n and rowlab[k] == c:
                        r, last = k + 1, k
                    else:
                        break
                else:
                    break
            segs.append({'color': c, 'y0': y0 + rs, 'y1': y0 + last})
        if segs:
            bars.append({'x0': x0 + s, 'x1': x0 + e - 1, 'xc': x0 + (s + e - 1) / 2, 'segs': segs})
    bars.sort(key=lambda b: b['xc'])
    return bars


def err_top(a, panel, xc, y_fill_top):
    """柱顶以上（y_fill_top 之上）连续深色竖线的最高点"""
    xc = int(round(xc))
    dark = is_dark(a)
    top, misses, y = y_fill_top, 0, y_fill_top
    while y > panel['top']:
        y -= 1
        if dark[y, xc - 1:xc + 2].any():
            top, misses = y, 0
        else:
            misses += 1
            if misses > 1:
                break
    return top


def bar_records(a, panel, A, B, legend_box=None):
    out = []
    for b in extract_bars(a, panel, legend_box=legend_box):
        segs, rec = b['segs'], {'xc': b['xc'], 'segs': []}
        for i, s in enumerate(segs):
            top = s['y0'] - 1.5 if i == 0 else (segs[i - 1]['y1'] + s['y0']) / 2
            bot = panel['bottom'] if i == len(segs) - 1 else (s['y1'] + segs[i + 1]['y0']) / 2
            rec['segs'].append({'color': s['color'], 'top_y': top, 'bot_y': bot,
                                'value': (A * top + B) - (A * bot + B)})
        et = err_top(a, panel, b['xc'], segs[0]['y0'] - 3)
        rec['upper'] = A * et + B
        out.append(rec)
    return out


# ----------------------------------------------------------------------------- lines
def line_marker(a, panel, rgb, xc, tol=45):
    x0 = int(round(xc))
    m = color_mask(a, rgb, tol)
    colm = m[:, x0 - 1:x0 + 2].any(axis=1)
    ys = np.where(colm[panel['top']:panel['bottom']])[0] + panel['top']
    clusters, cur = [], [ys[0]]
    for y in ys[1:]:
        if y - cur[-1] <= 3:
            cur.append(y)
        else:
            clusters.append(cur)
            cur = [y]
    clusters.append(cur)
    c = max(clusters, key=len)
    return (c[0] + c[-1]) / 2, int(c[0]), int(c[-1])


def digitize_lines():
    rows = []
    figs = {
        'fig3_TotalP_AB.png': [
            ('A', 'edge', {'spine_x': 114, 'top': 23, 'bottom': 573, 'x1': 725},
             [('gray', 'CK'), ('purple', 'PFFE'), ('green', 'PFFE+HA')], [1.2, 1.1, 1.0, 0.9, 0.8, 0.7, 0.6]),
            ('B', 'center', {'spine_x': 839, 'top': 23, 'bottom': 573, 'x1': 1445},
             [('gray', 'CK'), ('purple', 'PFFC'), ('green', 'PFFC+HA')], [2.7, 2.4, 2.1, 1.8, 1.5, 1.2, 0.9, 0.6])],
        'fig3_cumulative_migration.png': [
            ('A', 'edge', {'spine_x': 116, 'top': 20, 'bottom': 565, 'x1': 732},
             [('purple', 'PFFE'), ('green', 'PFFE+HA')], [4, 3, 2, 1, 0]),
            ('B', 'center', {'spine_x': 843, 'top': 20, 'bottom': 565, 'x1': 1457},
             [('purple', 'PFFC'), ('green', 'PFFC+HA')], [10, 8, 6, 4, 2, 0])],
        'fig4_OlsenP_PAC.png': [
            ('A', 'edge', {'spine_x': 100, 'top': 19, 'bottom': 474, 'x1': 699},
             [('gray', 'CK'), ('purple', 'PFFE'), ('green', 'PFFE+HA')], [300, 250, 200, 150, 100, 50, 0]),
            ('B', 'center', {'spine_x': 763, 'top': 19, 'bottom': 474, 'x1': 1361},
             [('gray', 'CK'), ('purple', 'PFFC'), ('green', 'PFFC+HA')], [1500, 1200, 900, 600, 300, 0]),
            ('C', 'edge', {'spine_x': 100, 'top': 552, 'bottom': 1006, 'x1': 699},
             [('gray', 'CK'), ('purple', 'PFFE'), ('green', 'PFFE+HA')], [40, 30, 20, 10, 0]),
            ('D', 'center', {'spine_x': 763, 'top': 552, 'bottom': 1006, 'x1': 1361},
             [('gray', 'CK'), ('purple', 'PFFC'), ('green', 'PFFC+HA')], [80, 60, 40, 20, 0])],
    }
    meta = {
        'fig3_TotalP_AB.png': ('Fig.3', 'total_p', 'g/kg'),
        'fig3_cumulative_migration.png': ('Fig.3', 'cumulative_migration', '%'),
        'fig4_OlsenP_PAC.png': ('Fig.4', 'olsen_p', 'mg/kg'),
    }
    for fname, panels in figs.items():
        a = load(fname)
        for pname, grp, panel, series, yvals in panels:
            ty = find_yticks(a, panel)
            tx = find_xticks(a, panel)
            assert len(ty) == len(yvals) and len(tx) == 3, (fname, pname, ty, tx)
            A, B = calibrate(ty, yvals)
            for col, trt in series:
                for xc, day in zip(tx, (15, 45, 90)):
                    cy, ty0, by0 = line_marker(a, panel, LINE_COLORS[col], xc)
                    mean = A * cy + B
                    se = abs(A * ty0 - A * by0) / 2 if trt != 'CK' else 0.0
                    fig, var, unit = meta[fname]
                    if fname.startswith('fig4') and pname in ('C', 'D'):
                        var, unit = 'pac_digitized', '%'
                    rows.append(dict(figure=fig, panel=pname, variable=var, unit=unit, group=grp,
                                     treatment=trt, time_day=day, distance_mm='', mean=round(mean, 3),
                                     se=round(abs(se), 3), source_file=fname))
    return rows


def digitize_bars():
    rows = []

    # ---- Fig.5 stacked P fractions (active=orange bottom, slowly=green, stable=purple top)
    for fname, grp in [('fig5_P_fractions_edge.png', 'PFFE'), ('fig5_P_fractions_center.png', 'PFFC')]:
        a = load(fname)
        panel = {'spine_x': 89 if 'edge' in fname else 88, 'top': 93, 'bottom': 938,
                 'x1': 1449 if 'edge' in fname else 1448}
        A, B = calibrate([93.5, 262.5, 431.5, 600.5, 769.5, 938.0], [100, 80, 60, 40, 20, 0])
        bars = bar_records(a, panel, A, B)
        assert len(bars) == 9, (fname, len(bars))
        trts = ['CK', grp, grp + '+HA']
        cmap = {'orange': 'active_p', 'green': 'slowly_available_p', 'purple': 'stable_p'}
        units = {'orange': '% of TP', 'green': '% of TP', 'purple': '% of TP'}
        for i, b in enumerate(bars):
            day, trt = (15, 45, 90)[i // 3], trts[i % 3]
            for s in b['segs']:
                rows.append(dict(figure='Fig.5', panel='stacked', variable=cmap[s['color']], unit='%',
                                 group=grp, treatment=trt, time_day=day, distance_mm='',
                                 mean=round(s['value'], 2), se='', source_file=fname))

    # ---- Fig.6 MBC/MBP ratio
    a = load('fig6_MBC_MBP_ratio.png')
    A, B = calibrate([25.5, 119.5, 213.0, 307.0, 400.5, 494.0, 587.0], [12, 10, 8, 6, 4, 2, 0])
    for pi, (spine, x1, grp) in enumerate([(74, 729, 'PFFE'), (801, 1454, 'PFFC')]):
        panel = {'spine_x': spine, 'top': 25, 'bottom': 587, 'x1': x1}
        bars = bar_records(a, panel, A, B, legend_box=(spine + 300, 25, x1, 25 + 110))
        assert len(bars) == 9, (pi, len(bars))
        cmap = {'orange': 'CK', 'green': grp, 'purple': grp + '+HA'}
        for i, b in enumerate(bars):
            s = b['segs'][0]
            rows.append(dict(figure='Fig.6', panel=grp, variable='mbc_mbp_ratio', unit='ratio',
                             group=grp, treatment=cmap[s['color']], time_day=(15, 45, 90)[i // 3],
                             distance_mm='', mean=round(s['value'], 3),
                             se=round(max(b['upper'] - s['value'], 0), 3), source_file='fig6_MBC_MBP_ratio.png'))

    # ---- Fig.7 spatial Olsen-P / TP (3 time panels x 8 distances x 3 bars)
    spatial = [
        ('fig7_OlsenP_spatial_center.png', 'PFFC', 'olsen_p_spatial', 'mg/kg',
         [{'spine_x': 76, 'top': 50, 'bottom': 485, 'x1': 590},
          {'spine_x': 598, 'top': 50, 'bottom': 485, 'x1': 1114},
          {'spine_x': 1123, 'top': 50, 'bottom': 485, 'x1': 1620}],
         [41.5, 104.5, 168.5, 231.5, 295.0, 358.5, 421.5, 485.0], [70, 60, 50, 40, 30, 20, 10, 0]),
        ('fig7_OlsenP_spatial_edge.png', 'PFFE', 'olsen_p_spatial', 'mg/kg',
         [{'spine_x': 79, 'top': 50, 'bottom': 481, 'x1': 566},
          {'spine_x': 580, 'top': 50, 'bottom': 481, 'x1': 1097},
          {'spine_x': 1103, 'top': 50, 'bottom': 481, 'x1': 1616}],
         [41.5, 104.5, 167.0, 229.5, 292.5, 355.5, 418.5, 481.0], [70, 60, 50, 40, 30, 20, 10, 0]),
        ('fig7_TP_spatial_center.png', 'PFFC', 'tp_spatial', 'mg/kg',
         [{'spine_x': 86, 'top': 50, 'bottom': 471, 'x1': 595},
          {'spine_x': 610, 'top': 50, 'bottom': 471, 'x1': 1118},
          {'spine_x': 1128, 'top': 50, 'bottom': 471, 'x1': 1625}],
         [19.5, 132.5, 245.5, 358.5, 471.0], [1200, 900, 600, 300, 0]),
        ('fig7_TP_spatial_edge.png', 'PFFE', 'tp_spatial', 'mg/kg',
         [{'spine_x': 88, 'top': 50, 'bottom': 473, 'x1': 570},
          {'spine_x': 580, 'top': 50, 'bottom': 473, 'x1': 1110},
          {'spine_x': 1118, 'top': 50, 'bottom': 473, 'x1': 1631}],
         [19.0, 110.0, 201.0, 292.0, 382.5, 473.0], [1000, 800, 600, 400, 200, 0]),
    ]
    for fname, grp, var, unit, panels, ct, cv in spatial:
        a = load(fname)
        A, B = calibrate(ct, cv)
        for pi, p in enumerate(panels):
            lb = (p['spine_x'] + 230, p['top'], p['x1'], p['top'] + 130)
            bars = bar_records(a, p, A, B, legend_box=lb)
            assert len(bars) == 24, (fname, pi, len(bars))
            cmap = {'orange': 'CK', 'green': grp, 'purple': grp + '+HA'}
            for i, b in enumerate(bars):
                s = b['segs'][0]
                rows.append(dict(figure='Fig.7', panel='spatial', variable=var, unit=unit, group=grp,
                                 treatment=cmap[s['color']], time_day=(15, 45, 90)[pi],
                                 distance_mm=i // 3 + 1, mean=round(s['value'], 3),
                                 se=round(max(b['upper'] - s['value'], 0), 3), source_file=fname))
    return rows


def main():
    rows = digitize_lines() + digitize_bars()
    fields = ['figure', 'panel', 'variable', 'unit', 'group', 'treatment', 'time_day',
              'distance_mm', 'mean', 'se', 'source_file']
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f'[OK] wrote {len(rows)} digitized records -> {OUT}')


if __name__ == '__main__':
    main()