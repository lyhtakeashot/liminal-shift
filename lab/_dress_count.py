# -*- coding: utf-8 -*-
import json, sys
sys.path.insert(0, 'lab')
from _dress_verify import *

frames = load_frames(); houses = load_houses()
TILE=32; GW,GH=150,112

def tiles_center_in(rects):
    out=set()
    for gy in range(GH):
        for gx in range(GW):
            px=gx*TILE+16; py=gy*TILE+16
            for rx,ry,rw,rh in rects:
                if rx<=px<rx+rw and ry<=py<ry+rh:
                    out.add((gx,gy)); break
    return out

def tiles_overlap(rects):
    out=set()
    for gy in range(GH):
        for gx in range(GW):
            ax0,ay0=gx*TILE,gy*TILE; ax1,ay1=ax0+TILE,ay0+TILE
            for rx,ry,rw,rh in rects:
                if ax0<rx+rw and rx<ax1 and ay0<ry+rh and ry<ay1:
                    out.add((gx,gy)); break
    return out

def tiles_probe(rects):
    out=set()
    for gy in range(GH):
        for gx in range(GW):
            if not is_free(rects, gx*TILE+16, gy*TILE+16):
                out.add((gx,gy))
    return out

for f in frames['frames']:
    rects_nohouse=[]
    for sd in f['shapes']:
        if sd.get('type')=='house': continue
        if not bool(sd.get('solid',False)): continue
        t=sd['type']
        if t=='rect':
            r=sd['rect']; rects_nohouse.append((float(r[0]),float(r[1]),float(r[2]),float(r[3])))
        elif t=='circle':
            c=sd['center']; rr=float(sd['radius']); rects_nohouse.append((c[0]-rr,c[1]-rr,2*rr,2*rr))
        elif t=='polygon':
            rects_nohouse.extend(polygon_rects(sd['points']))
    print(f['id'], 'center_in', len(tiles_center_in(rects_nohouse)), 'overlap', len(tiles_overlap(rects_nohouse)), 'probe', len(tiles_probe(rects_nohouse)))