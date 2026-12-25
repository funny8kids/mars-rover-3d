#!/usr/bin/env python3
"""Render deterministic sensitivity figures from audits/tuning_stats.json."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
OUT = ROOT / 'out'; FIG = OUT / 'figures'; FIG.mkdir(parents=True, exist_ok=True)

def main():
    d = json.load(open(ROOT / 'audits' / 'tuning_stats.json'))
    poses = d['poses']
    keys = ['fog0.85','fog1.15','fog1.30','fogcol0.70','hemi0.60','hemi0.80','amb0.60',
            'fill0.50','fill0.75','ana0.25','ana0.40','ana0.55','bloom0.80','bloom0.967',
            'glow0.60','glowR9','R9_combined']
    labels = {
        'fog0.85':'fog density x0.85','fog1.15':'fog density x1.15','fog1.30':'fog density x1.30',
        'fogcol0.70':'fog color x0.70','hemi0.60':'hemi x0.60','hemi0.80':'hemi x0.80',
        'amb0.60':'amb x0.60','fill0.50':'fillM+C x0.50','fill0.75':'fillM+C x0.75',
        'ana0.25':'ana 0.25','ana0.40':'ana 0.40','ana0.55':'ana 0.55',
        'bloom0.80':'bloom x0.80','bloom0.967':'bloom x0.967','glow0.60':'R8 glow x0.60',
        'glowR9':'m6 R9 glow weights','R9_combined':'R9 combined (m6+m7+m8)'}
    # colour code groups
    def col(k):
        if k.startswith('fog'): return '#2c7fb8'
        if k.startswith('hemi'): return '#41b6c4'
        if k.startswith('amb'): return '#7fcdbb'
        if k.startswith('fill'): return '#c7e9b4'
        if k.startswith('ana'): return '#d95f0e'
        if k.startswith('bloom'): return '#fe9929'
        if k.startswith('glow'): return '#8c2d04'
        return '#54278f'
    # --- figure 1: ΔmeanY / ΔmedianY sorted bars, two panels
    fig, axes = plt.subplots(1, 2, figsize=(15, 7.8), sharey=True)
    for ax, (pname, p) in zip(axes, poses.items()):
        b = p['model_base_stats']
        vals = [p['factors'][k]['mean_y_255'] - b['mean_y_255'] for k in keys]
        vals2 = [p['factors'][k]['median_y_255'] - b['median_y_255'] for k in keys]
        y = np.arange(len(keys))
        ax.barh(y - 0.18, vals, height=0.36, color=[col(k) for k in keys], alpha=0.95, label='d meanY')
        ax.barh(y + 0.18, vals2, height=0.36, color=[col(k) for k in keys], alpha=0.45, hatch='//', label='d medianY')
        ax.axvline(0, color='#222', lw=0.8)
        ax.set_yticks(y); ax.set_yticklabels([labels[k] for k in keys], fontsize=9)
        ax.invert_yaxis(); ax.set_title(f'{pname}: baseline meanY {p["orig_stats"]["mean_y_255"]:.1f} / medianY {p["orig_stats"]["median_y_255"]:.1f} (/255)')
        ax.set_xlabel('change in luma vs model baseline (/255)')
        ax.grid(axis='x', alpha=0.25)
        for yi, v in zip(y, vals):
            ax.text(v - 0.25 if v < 0 else v + 0.25, yi - 0.18, f'{v:+.1f}', va='center', ha='right' if v < 0 else 'left', fontsize=7.5)
    axes[0].legend(loc='lower left', fontsize=8)
    fig.suptitle('R8 night grading sensitivity (offline forward model on m13 real SwiftShader captures)', fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.savefig(FIG / 'sensitivity_luma.png', dpi=150); plt.close(fig)

    # --- figure 2: 4 small panels deltas: T/B, bar%, B-R, cyan share
    metrics = [('top_bot_ratio', 'd top/bottom ratio', 1.0), ('bar_pct', 'd horizontal bar share (pp)', 1.0),
               ('mean_b_minus_r', 'd mean(B-R) (0..1)', 0.001), ('cyan_pct', 'd cyan share (pp)', 1.0)]
    fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))
    keys2 = ['fog1.15','fog1.30','fogcol0.70','hemi0.60','amb0.60','fill0.50','ana0.25','ana0.40','ana0.55','bloom0.80','glow0.60','glowR9','R9_combined']
    x = np.arange(len(keys2)); w = 0.38
    for ax, (mk, title, sc) in zip(axes.ravel(), metrics):
        for i, (pname, p) in enumerate(poses.items()):
            b = p['model_base_stats']
            vals = [(p['factors'][k][mk] - b[mk]) * sc for k in keys2]
            ax.bar(x + (i - 0.5) * w, vals, width=w, label=pname, color='#1f78b4' if i == 0 else '#e31a1c', alpha=0.85)
        ax.axhline(0, color='#222', lw=0.8); ax.set_xticks(x)
        ax.set_xticklabels([labels.get(k, k) for k in keys2], rotation=38, ha='right', fontsize=8)
        ax.set_title(title); ax.grid(axis='y', alpha=0.25); ax.legend(fontsize=8)
    fig.suptitle('R8 sensitivity: geometry/colour responses to single-knob changes', fontsize=12)
    fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.savefig(FIG / 'sensitivity_geometry.png', dpi=150); plt.close(fig)

    # --- figure 3: before/after R9 combined (2x2)
    fig, axes = plt.subplots(2, 2, figsize=(14, 8.2))
    for row, (pname, p) in enumerate(poses.items()):
        real = np.asarray(Image.open(ROOT / 'previews' / f'r8_{pname}_real.png').convert('RGB'))
        sim = np.asarray(Image.open(OUT / 'sim' / f'{pname}_R9_combined.png').convert('RGB'))
        axes[row, 0].imshow(real); axes[row, 0].axis('off')
        o = p['orig_stats']
        axes[row, 0].set_title(f'{pname} R8 real: mean {o["mean_y_255"]:.1f}, median {o["median_y_255"]:.1f}, bar {o["bar_pct"]:.2f}%', fontsize=10)
        axes[row, 1].imshow(sim); axes[row, 1].axis('off')
        s = p['factors']['R9_combined']
        axes[row, 1].set_title(f'{pname} model R9 (m6+m7+m8): mean {s["mean_y_255"]:.1f}, median {s["median_y_255"]:.1f}, bar {s["bar_pct"]:.2f}%', fontsize=10)
    fig.suptitle('R8 baseline vs model-predicted R9 module defaults (offline forward model; no wet-ground/rain-lens yet)', fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.96]); fig.savefig(FIG / 'r9_before_after.png', dpi=140); plt.close(fig)

    # --- figure 4: glow weights R8 vs R9 and height profiles
    lobes = d['constants']['r8_weights']; r9 = d['constants']['m6_weights']
    names = ['17 amber','72 cyan','105 amber','110 violet','141 magenta','216 violet','264 blue','285 cyan','305 rose','345 amber']
    fig, ax = plt.subplots(figsize=(11, 4.2))
    xx = np.arange(len(lobes)); w = 0.38
    ax.bar(xx - w/2, lobes, width=w, label='R8 weights (sum 5.677)', color='#d95f02')
    ax.bar(xx + w/2, r9, width=w, label='m6 R9 weights (sum 3.539, x0.623)', color='#1b9e77')
    for i, (a, b) in enumerate(zip(lobes, r9)):
        ax.text(i + w/2, b + 0.012, f'{b/a:.2f}x', ha='center', fontsize=8)
    ax.set_xticks(xx); ax.set_xticklabels(names, rotation=20, ha='right', fontsize=8)
    ax.set_ylabel('lobe weight'); ax.set_title('Horizon glow-dome lobe weights: R8 vs m6 R9 (x0.912 height profile -> total energy ~0.57x)')
    ax.legend(); ax.grid(axis='y', alpha=0.25); fig.tight_layout(); fig.savefig(FIG / 'glow_weights.png', dpi=150); plt.close(fig)
    print('figures written to', FIG)

if __name__ == '__main__':
    main()
