# -*- coding: utf-8 -*-
"""用平灰底做颜色抠像：动态模糊本来就是「人物色 × 透明度 + 灰底」，
   按与灰底的色距反推透明度，模糊就还原成半透明，而不是一块灰色残影。"""
import os, numpy as np
_RB=None
from PIL import Image, ImageSequence
import scipy.ndimage as nd
BG = np.array([152.0,154.0,150.0])
LO, HI, GAM = 24.0, 58.0, 2.1   # 色距小于 LO 全透明，大于 HI 全不透明；GAM 把中间的淡影压掉

def matte(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    d = np.sqrt(((a-BG)**2).sum(2))
    al = np.clip((d-LO)/(HI-LO), 0, 1) ** GAM
    # 只留主体，去掉零散噪点
    core = al > 0.55
    lab,n = nd.label(core)
    if n > 1:
        sz = nd.sum(core, lab, range(1,n+1))
        al = np.where(nd.binary_dilation(lab==int(np.argmax(sz))+1, iterations=3), al, 0)
    elif n == 0:
        return None
    # 身体内部被灰色衣甲打出的小洞补回来（封闭的小块才补，边缘的模糊不补）
    holes = nd.binary_fill_holes(al > 0.5) & (al <= 0.5)
    lh,nh = nd.label(holes)
    if nh:
        for i,s in enumerate(nd.sum(holes, lh, range(1,nh+1)), start=1):
            if s < 4000: al = np.where(lh==i, 1.0, al)
    # 反算颜色：去掉半透明处混进来的灰底
    e = np.maximum(al, 1e-3)[...,None]
    rgb = np.clip((a - (1-e)*BG)/e, 0, 255)
    out = np.dstack([rgb, al*255.0]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')

def _rembg(im):
    global _RB
    if _RB is None:
        from rembg import new_session; _RB=new_session('isnet-general-use')
    from rembg import remove
    return remove(im.convert('RGBA'), session=_RB, alpha_matting=False)

def cut_frame(fr):
    """优先用灰底抠像；特效把底色染了导致抠不出来时，退回 rembg"""
    q = matte(fr)
    if q is not None:
        a = np.asarray(q)[:,:,3]
        if (a > 128).mean() < 0.42:     # 覆盖正常
            return q
    r = _rembg(fr)
    a = np.asarray(r).copy()
    m = a[:,:,3] > 80
    lab,n = nd.label(m)
    if n > 1:
        sz = nd.sum(m, lab, range(1,n+1))
        a[:,:,3] = np.where(lab==int(np.argmax(sz))+1, a[:,:,3], 0)
    return Image.fromarray(a)

def cut_clip(key, act, src='/mnt/user-data/uploads/output', raw='h3raw'):
    p = os.path.join(src, 'PK_%s_%s_00001_.webp'%(key,act))
    if not os.path.exists(p): return 0
    d = os.path.join(raw, key); os.makedirs(d, exist_ok=True)
    k = 0
    for i,fr in enumerate(ImageSequence.Iterator(Image.open(p))):
        q = cut_frame(fr)
        if q is None: continue
        q.save(os.path.join(d, '%s_%d.png'%(act,i))); k += 1
    return k
