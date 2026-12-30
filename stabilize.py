# -*- coding: utf-8 -*-
"""逐帧对齐：保留平缓的位移趋势，削掉生成视频留下的高频抖动。
   锚点 = 脚线 y、下半身中心 x、整体高度（缩放代理）。"""
import numpy as np
from PIL import Image

def anchors(a, thr=120):   # 灰底抠像后边缘是软的，量实体部分才准
    m = a > thr
    if m.sum() < 120: return None
    rows = np.where(m.any(1))[0]
    top, foot = int(rows[0]), int(rows[-1])
    hgt = foot - top + 1
    lo = max(top, foot - int(hgt*0.38))
    band = m[lo:foot+1]
    if band.sum() < 40: band = m[max(top, foot-6):foot+1]
    ys, xs = np.where(band)
    if len(xs) < 20: return None
    return (float(foot), float(xs.mean()), float(hgt))

def smooth(v, k=3):
    """保边的滑动平均；两端用可用的窗口"""
    v = np.asarray(v, float); n = len(v); r = k//2
    out = np.empty(n)
    for i in range(n):
        a, b = max(0, i-r), min(n, i+r+1)
        out[i] = v[a:b].mean()
    return out

def stabilize(path, n=9, smax=0.07, dmax=0.14, thr=0.45):
    im = Image.open(path).convert('RGBA')
    fw = im.width // n; H = im.height
    fr = [im.crop((i*fw,0,(i+1)*fw,H)) for i in range(n)]
    an = [anchors(np.asarray(f)[:,:,3]) for f in fr]
    idx = [i for i,x in enumerate(an) if x]
    if len(idx) < 5: return 0
    foot = np.array([an[i][0] if an[i] else np.nan for i in range(n)])
    cx   = np.array([an[i][1] if an[i] else np.nan for i in range(n)])
    hgt  = np.array([an[i][2] if an[i] else np.nan for i in range(n)])
    for v in (foot,cx,hgt):                      # 补齐缺帧
        bad=np.isnan(v)
        if bad.any(): v[bad]=np.interp(np.flatnonzero(bad),np.flatnonzero(~bad),v[~bad])
    tf, tc, th = smooth(foot), smooth(cx), smooth(hgt)
    out = Image.new('RGBA', im.size, (0,0,0,0)); moved = 0
    for i,f in enumerate(fr):
        if an[i] is None: out.paste(f,(i*fw,0)); continue
        s  = float(np.clip(th[i]/max(hgt[i],1.0), 1-smax, 1+smax))
        dx = float(np.clip(tc[i]-cx[i]*s,   -fw*dmax, fw*dmax))
        dy = float(np.clip(tf[i]-foot[i]*s, -H*dmax,  H*dmax))
        if abs(s-1)<0.003 and abs(dx)<thr and abs(dy)<thr:
            out.paste(f,(i*fw,0)); continue
        m = (1/s, 0, -dx/s, 0, 1/s, -dy/s)
        out.paste(f.transform((fw,H), Image.AFFINE, m, resample=Image.BICUBIC),(i*fw,0))
        moved += 1
    out.save(path,'WEBP',quality=90,method=4)
    return moved

def jitter(path, n=9):
    """高频抖动量：相邻帧之间锚点差的中位绝对值"""
    im = Image.open(path).convert('RGBA'); fw=im.width//n
    v=[anchors(np.asarray(im.crop((i*fw,0,(i+1)*fw,im.height)))[:,:,3]) for i in range(n)]
    v=[x for x in v if x]
    if len(v)<5: return None
    d=lambda j: np.median(np.abs(np.diff([x[j] for x in v])))
    return (round(float(d(0)),2), round(float(d(1)),2), round(float(d(2)),2))
