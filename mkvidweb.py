# -*- coding: utf-8 -*-
"""视频 -> 动作条。
   一个角色的五个动作共用一张画布、一条脚底线、一个缩放，
   这样引擎切动作时人不会跳、不会变大小。"""
import os, sys, json, numpy as np, cv2
from PIL import Image, ImageSequence
from rembg import remove, new_session
SESS=new_session('isnet-general-use')
FH=256
ACTS=['idle','atk','cst','grd','ddg']
NF={'atk':9,'cst':7,'grd':6,'ddg':7,'idle':6}
SPAN={'atk':(8,40),'cst':(4,36),'grd':(6,34),'ddg':(4,30),'idle':(0,40)}

def cut(im):
    c=remove(im.convert('RGBA'), session=SESS, alpha_matting=False)
    a=np.asarray(c).astype(np.float32); al=a[...,3]
    core=(al>235).astype(np.uint8)
    if core.any():
        rgb=a[:,:,:3].astype(np.uint8).copy()
        k3=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))
        filled=cv2.bitwise_and(rgb,rgb,mask=core); m=core.copy()
        for _ in range(4):
            dil=cv2.dilate(filled,k3); md=cv2.dilate(m,k3)
            gr=(md>0)&(m==0); filled[gr]=dil[gr]; m=md
        edge=(al>0)&(core==0)&(m>0)
        a[:,:,:3][edge]=filled[edge]
    a[...,3]=255.0*np.clip((al/255.0-0.13)/0.73,0,1)**0.60
    return a.astype(np.uint8)

def bbox(a, th=18):
    ys,xs=np.where(a[:,:,3]>th)
    if not len(ys):return None
    return int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())

def pack(key, D='/mnt/user-data/uploads/output/', out='vidweb'):
    os.makedirs(out,exist_ok=True)
    frames={}
    for act in ACTS:
        p=D+'V_%s_%s_00001_.webp'%(key,act)
        if not os.path.exists(p): return None
        im=Image.open(p); fr=[f.copy() for f in ImageSequence.Iterator(im)]
        s,e=SPAN[act]; e=min(e,len(fr)-1); n=NF[act]
        idx=[int(round(s+(e-s)*i/(n-1))) for i in range(n)]
        frames[act]=[cut(fr[i]) for i in idx]
    # 全角色统一的包围盒
    U=[9e9,9e9,-1,-1]
    for act in ACTS:
        for a in frames[act]:
            b=bbox(a)
            if not b:continue
            U=[min(U[0],b[0]),min(U[1],b[1]),max(U[2],b[2]),max(U[3],b[3])]
    x0,y0,x1,y1=[int(v) for v in U]
    cw,ch=x1-x0+1,y1-y0+1
    FW=max(1,int(round(cw*FH/ch)))
    # 待机那一帧的身高与脚底，用来定人物在镜头里多高、脚踩在哪
    ib=bbox(frames['idle'][0]) or (x0,y0,x1,y1)
    bh=(ib[3]-ib[1]+1)/ch
    fy=(ib[3]-y0+1)/ch
    meta={'ar':round(FW/FH,4),'bh':round(bh,4),'fy':round(fy,4),'n':{}}
    tot=0
    for act in ACTS:
        n=len(frames[act])
        sheet=Image.new('RGBA',(FW*n,FH),(0,0,0,0))
        for i,a in enumerate(frames[act]):
            f=Image.fromarray(a,'RGBA').crop((x0,y0,x1+1,y1+1)).resize((FW,FH),Image.LANCZOS)
            sheet.paste(f,(i*FW,0),f)
        p='%s/%s_%s.webp'%(out,key,act)
        sheet.save(p,'WEBP',quality=58,method=6)
        meta['n'][act]=n; tot+=os.path.getsize(p)
    meta['kb']=round(tot/1024,1)
    return meta

if __name__=='__main__':
    ks=sys.argv[1:] or ['h00']
    allm={}
    if os.path.exists('vid_meta.json'):
        allm=json.load(open('vid_meta.json',encoding='utf-8'))
    for k in ks:
        m=pack(k)
        if m is None: print('%-4s  MISSING'%k); continue
        allm[k]=m
        print('%-4s ar %.3f bh %.3f fy %.3f  %6.1f KB  %s'%(k,m['ar'],m['bh'],m['fy'],m['kb'],m['n']))
    json.dump(allm,open('vid_meta.json','w'),ensure_ascii=False)
    print('total %.1f KB over %d characters'%(sum(v['kb'] for v in allm.values()), len(allm)))
