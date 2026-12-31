#!/usr/bin/env python3
"""Convert gds/ota.gds into docs/gds3d.json for the 3D viewer (needs: pip install klayout)."""
import json, os, sys
import klayout.db as db

HERE = os.path.dirname(os.path.abspath(__file__))
GDS = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'gds', 'ota.gds')
# name, GDS layer/datatype, z bottom, z top (um, not to scale vertically), kind, colour
STACK = [('nwell', (64, 20), -0.4, 0.0, 'poly', '#3f6b4a'), ('diff', (65, 20), 0.0, 0.12, 'poly', '#6fbf5c'),
         ('tap', (65, 44), 0.0, 0.12, 'poly', '#9bd27a'), ('poly', (66, 20), 0.33, 0.51, 'poly', '#d8434a'),
         ('licon', (66, 44), 0.12, 0.94, 'cut', '#8a8a8a'), ('li1', (67, 20), 0.94, 1.04, 'poly', '#b98ee6'),
         ('mcon', (67, 44), 1.04, 1.38, 'cut', '#9a9a9a'), ('met1', (68, 20), 1.38, 1.74, 'poly', '#4f86f7'),
         ('via1', (68, 44), 1.74, 2.01, 'cut', '#b0b0b0'), ('met2', (69, 20), 2.01, 2.37, 'poly', '#e86fb4'),
         ('via2', (69, 44), 2.37, 2.79, 'cut', '#c4c4c4'), ('met3', (70, 20), 2.79, 3.63, 'poly', '#4cc38a'),
         ('capm', (89, 44), 3.68, 3.78, 'poly', '#f2f2f2'), ('via3', (70, 44), 3.63, 4.02, 'cut', '#d4d4d4'),
         ('met4', (71, 20), 4.02, 4.87, 'poly', '#f0a35e')]
PIN_LAYERS = [(67, 5), (68, 5), (69, 5), (70, 5), (71, 5), (67, 16), (68, 16), (69, 16), (70, 16), (71, 16)]

lay = db.Layout(); lay.read(GDS); top = lay.top_cell(); dbu = lay.dbu
r3 = lambda v: round(v * dbu, 3)
out = {'bbox': [round(v, 3) for v in (top.dbbox().left, top.dbbox().bottom, top.dbbox().right, top.dbbox().top)], 'layers': [], 'pins': []}
for name, (l, d), z0, z1, kind, col in STACK:
    li = lay.find_layer(l, d)
    if li is None: continue
    reg = db.Region(top.begin_shapes_rec(li))
    L = dict(name=name, z0=z0, z1=z1, kind=kind, color=col)
    if kind == 'cut':
        L['boxes'] = [r3(c) for p in reg.each() for b in [p.bbox()] for c in (b.left, b.bottom, b.right, b.top)]
    else:
        L['polys'] = [[r3(c) for pt in p.each_point_hull() for c in (pt.x, pt.y)] for p in reg.merged().each()]
    out['layers'].append(L)
seen = set()
for l, d in PIN_LAYERS:
    li = lay.find_layer(l, d)
    if li is None: continue
    for s in top.shapes(li).each():          # top-level labels only (the OTA pins)
        if s.is_text() and s.text_string not in seen:
            seen.add(s.text_string); out['pins'].append([s.text_string, r3(s.text.x), r3(s.text.y)])
json.dump(out, open(os.path.join(HERE, 'gds3d.json'), 'w'), separators=(',', ':'))
print('layers', [(L['name'], len(L.get('polys', L.get('boxes', [])))) for L in out['layers']], 'pins', out['pins'], 'bbox', out['bbox'])
