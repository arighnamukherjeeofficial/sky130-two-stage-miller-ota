#!/usr/bin/env python3
"""Top-view plot of gds/ota.gds with device names (docs/img/layout.png, paper/fig/layout.pdf)."""
import os, sys
import klayout.db as db
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Patch

HERE = os.path.dirname(os.path.abspath(__file__))
lay = db.Layout(); lay.read(os.path.join(HERE, '..', 'gds', 'ota.gds')); top = lay.top_cell()
LAYERS = [('nwell', (64, 20), '#9fc7a8', 0.35), ('poly', (66, 20), '#d8434a', 0.9), ('met1', (68, 20), '#4f86f7', 0.55),
          ('met2', (69, 20), '#e86fb4', 0.8), ('met3', (70, 20), '#4cc38a', 0.55), ('met4', (71, 20), '#f0a35e', 0.6),
          ('capm', (89, 44), '#d8c08f', 0.9)]
# device name from the placement origin of each generated cell (layout/ota_place.tcl)
PLACE = {'M8': (6.1, 0), 'M5': (16, 0), 'M7': (50, 0), 'M1': (0, 20), 'M2': (24, 20), 'M3': (0, 45),
         'M4': (24, 45), 'M6': (50, 45), 'R1': (100, 50), 'C1 (MIM)': (100, 0)}
fig, ax = plt.subplots(figsize=(10.2, 5.1), dpi=120)
for name, (l, d), col, a in LAYERS:
    li = lay.find_layer(l, d)
    if li is None: continue
    for p in db.Region(top.begin_shapes_rec(li)).merged().each():
        pts = [(q.x * lay.dbu, q.y * lay.dbu) for q in p.each_point_hull()]
        ax.add_patch(Polygon(pts, closed=True, fc=col, ec='none', alpha=a, lw=0))
boxes = [i.dbbox() for i in top.each_inst()]
for dev, (x, y) in PLACE.items():
    b = min(boxes, key=lambda b: (b.left - x) ** 2 + (b.bottom - y) ** 2)
    cx, cy = (b.left + b.right) / 2, (b.bottom + b.top) / 2
    if b.height() < 6: cy = b.top + 2.2                     # small devices: name above the cell
    ax.text(cx, cy, dev, ha='center', va='center', fontsize=10, weight='bold',
            bbox=dict(fc='white', ec='none', alpha=0.75, pad=1.5))
for li in [lay.find_layer(l, 5) for l in (67, 68, 69, 70, 71)]:
    if li is None: continue
    for s in top.shapes(li).each():
        if s.is_text():
            ax.text(s.text.x * lay.dbu + 1, s.text.y * lay.dbu + 1, s.text_string, color='#b0002a', fontsize=9)
bb = top.dbbox()
ax.set_xlim(bb.left - 3, bb.right + 3); ax.set_ylim(bb.bottom - 3, bb.top + 3); ax.set_aspect('equal')
ax.set_xlabel('x (µm)'); ax.set_ylabel('y (µm)')
ax.legend(handles=[Patch(fc=c, alpha=a, label=n) for n, _, c, a in LAYERS if n not in ('nwell',)],
          loc='upper center', bbox_to_anchor=(0.5, 1.12), ncol=6, frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig(os.path.join(HERE, 'img', 'layout.png'))
pdf = os.path.join(HERE, '..', 'paper', 'fig', 'layout.pdf')
if os.path.isdir(os.path.dirname(pdf)): fig.savefig(pdf)
print('size %.2f x %.2f um' % (bb.width(), bb.height()))
