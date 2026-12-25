#!/usr/bin/env python3
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import predict_grade as pg

def run(tag, grade, names=None, **kw):
    names = names or pg.VIEWS
    out = {}
    for n in names:
        img = pg.predict(n, grade, kw)
        pg.save(f'pred_{tag}_{n.replace("r9_","")}', img)
    return names

if __name__ == '__main__':
    import subprocess
    for tag, kw in [
        ('v4a', {}),
        ('v4_wbonly', dict(cool_w=0.0, hot_w=0.0, floor_toe=(0,0,0), floor_sh=(0,0,0))),
        ('v4_wb05', dict(wb_w=0.5, cool_w=0.0, hot_w=0.0, floor_toe=(0,0,0), floor_sh=(0,0,0))),
    ]:
        names = run(tag, pg.grade_v4, pg.VIEWS + ['r9_storm'], **kw)
        print('done', tag, len(names))
