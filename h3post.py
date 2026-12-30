# -*- coding: utf-8 -*-
"""H3 动画 webp → 动作条：抠底、同一角色五段共用一个画框、等高缩放。
   共用画框是刻意的：帧与帧画框不一致就会在游戏里看起来人在跳。"""
import os, json, numpy as np
from PIL import Image, ImageSequence
import scipy.ndimage as nd
from rembg import remove, new_session
SESS=new_session('isnet-general-use')
SRC='/mnt/user-data/uploads/output'
RAW='h3raw'; OUT='vidweb'; FH=256
ACTS=['idle','atk','cst','grd','ddg']

def cut_clip(key, act):
    p=os.path.join(SRC,'PK_%s_%s_00001_.webp'%(key,act))
    if not os.path.exists(p): return []
    d=os.path.join(RAW,key); os.makedirs(d,exist_ok=True)
    out=[]
    for i,fr in enumerate(ImageSequence.Iterator(Image.open(p))):
        im=fr.convert('RGBA')
        cut=remove(im, session=SESS, alpha_matting=False)
        a=np.asarray(cut).copy()
        m=a[:,:,3]>80
        lab,n=nd.label(m)
        if n>1:                      # 只留主体，去掉零散碎块
            sizes=nd.sum(m,lab,range(1,n+1))
            keep=int(np.argmax(sizes))+1
            a[:,:,3]=np.where(lab==keep, a[:,:,3], 0)
        q=os.path.join(d,'%s_%d.png'%(act,i))
        Image.fromarray(a).save(q); out.append(q)
    return out

def union_box(paths, pad=0.035):
    x0=y0=10**9; x1=y1=-1
    for p in paths:
        al=np.asarray(Image.open(p))[:,:,3]
        m=al>26
        if not m.any(): continue
        ys,xs=np.where(m)
        x0=min(x0,int(xs.min())); x1=max(x1,int(xs.max()))
        y0=min(y0,int(ys.min())); y1=max(y1,int(ys.max()))
    if x1<0: return None
    w=x1-x0+1; h=y1-y0+1
    px=int(w*pad); py=int(h*pad)
    return (max(0,x0-px), max(0,y0-py), x1+px+1, y1+py+1)

def fig_height(path):
    al=np.asarray(Image.open(path))[:,:,3]; m=al>26
    if not m.any(): return None
    ys=np.where(m.any(1))[0]; return int(ys[-1]-ys[0]+1), int(ys[-1])

def build_char(key, stand=0.78, footline=0.97):
    """统一口径：每个角色的站立身高都占画面同一比例，避免有人大有人小。
       画框仍然五段共用，保证帧间不漂。"""
    per={}
    for a in ACTS:
        fs=sorted([os.path.join(RAW,key,f) for f in os.listdir(os.path.join(RAW,key))
                   if f.startswith(a+'_')], key=lambda p:int(p.rsplit('_',1)[1].split('.')[0]))
        if fs: per[a]=fs
    if not per: return None
    ref=per.get('idle', per[list(per)[0]])[0]
    fh=fig_height(ref)
    if not fh: return None
    hstand, foot = fh
    box=union_box([p for v in per.values() for p in v])
    if not box: return None
    # 源图上一个画框单位应该有多高：站立身高 = stand * FH
    srcH = hstand / stand
    srcW = max(box[2]-box[0], 1) * 1.04
    cx = (box[0]+box[2])/2.0
    # 脚线落在画面 footline 处
    y1 = foot + srcH*(1.0-footline); y0 = y1 - srcH
    x0 = cx - srcW/2.0; x1 = cx + srcW/2.0
    fw = max(8, int(round(srcW*FH/srcH)))
    crop=(int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1)))
    n={}
    for a,fs in per.items():
        st=Image.new('RGBA',(fw*len(fs),FH),(0,0,0,0))
        for i,p in enumerate(fs):
            im=Image.open(p).convert('RGBA')
            pad=Image.new('RGBA',(im.width*3,im.height*3),(0,0,0,0))
            pad.paste(im,(im.width,im.height))
            c=(crop[0]+im.width, crop[1]+im.height, crop[2]+im.width, crop[3]+im.height)
            st.paste(pad.crop(c).resize((fw,FH),Image.LANCZOS),(i*fw,0))
        st.save('%s/%s_%s.webp'%(OUT,key,a),'WEBP',quality=90,method=4)
        n[a]=len(fs)
    # bh/fy 必须跟着重排一起更新，否则引擎按旧值算高度，角色大小就乱了
    import numpy as _np
    from PIL import Image as _Im
    _im=_Im.open(os.path.join(OUT,'%s_idle.webp'%key)).convert('RGBA')
    _fw=_im.width//n['idle']
    _a=_np.asarray(_im.crop((0,0,_fw,_im.height)))[:,:,3]
    # 只量身体：举过头顶的刀剑很细，腐蚀一下就没了，按外框算会把身子压小
    from scipy import ndimage as _nd
    _m=_a>120; _ys=_np.where(_m.any(axis=1))[0]
    if len(_ys):
        _bot=_ys[-1]; _bbox=(_bot-_ys[0]+1)/_im.height
        _er=_nd.binary_erosion(_m,_np.ones((9,9)))
        _lb,_nn=_nd.label(_er)
        if _nn:
            _sz=_nd.sum(_er,_lb,range(1,_nn+1)); _er=(_lb==int(_np.argmax(_sz))+1)
        _rr=_np.where(_er.any(axis=1))[0]
        _body=((_bot-_rr[0]+1)/_im.height) if len(_rr) else _bbox
        _bh=round(float(max(_body,_bbox*0.62)),4); _fy=round(float((_bot+1)/_im.height),4)
    else:
        _bh,_fy=0.78,0.97
    return {'n':n,'ar':round(fw/FH,4),'fw':fw,'bh':_bh,'fy':_fy}
