# -*- coding: utf-8 -*-
"""同一角色的五段动作都从同一个起手站姿开始，用这点把各段朝向对齐到 atk。"""
import numpy as np, json, os
from PIL import Image
ACTS=['idle','atk','cst','grd','ddg']
def f0(p,S=200):
    im=Image.open(p).convert('RGBA'); fw=im.width//9
    f=im.crop((0,0,fw,im.height)); b=f.getbbox()
    if not b: return None,None
    c=f.crop(b).resize((S,S),Image.LANCZOS)
    a=np.asarray(c)[:,:,3].astype(np.float32)/255.
    return np.asarray(c.convert('L')).astype(np.float32)/255.*a, a
def ncc(x,y,ax,ay):
    m=(ax>0.3)|(ay>0.3)
    if m.sum()<200: return -1.
    a=x[m]-x[m].mean(); b=y[m]-y[m].mean()
    d=np.sqrt((a*a).sum()*(b*b).sum())
    return float((a*b).sum()/d) if d>1e-6 else -1.
def plan(keys):
    out={}
    for k in keys:
        rp='vidweb/%s_atk.webp'%k
        if not os.path.exists(rp): continue
        ref=f0(rp)
        for act in ACTS:
            if act=='atk': continue
            p='vidweb/%s_%s.webp'%(k,act)
            if not os.path.exists(p): continue
            g,a=f0(p)
            s0=ncc(g,ref[0],a,ref[1]); s1=ncc(g[:,::-1],ref[0],a[:,::-1],ref[1])
            if s1>s0: out[k+'_'+act]=round(s1-s0,3)
    return out
def apply(flips, meta=None):
    """每段动作的帧数不同、帧宽相同，必须按本段的帧数切，不能一律按 9"""
    import json
    meta = meta or json.load(open('vid_meta.json',encoding='utf-8'))
    done=0
    for key in flips:
        k,act = key.split('_')
        n = meta[k]['n'].get(act, 9)
        p='vidweb/%s.webp'%key
        im=Image.open(p).convert('RGBA'); fw=im.width//n
        out=Image.new('RGBA',im.size,(0,0,0,0))
        for i in range(n):
            out.paste(im.crop((i*fw,0,(i+1)*fw,im.height)).transpose(Image.FLIP_LEFT_RIGHT),(i*fw,0))
        out.save(p,'WEBP',quality=90,method=4); done+=1
    return done
