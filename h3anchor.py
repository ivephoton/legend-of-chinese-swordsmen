# -*- coding: utf-8 -*-
"""把转身片的中段帧洗成干净基准：抠图 → 只留最大连通块（去掉飘的花瓣碎屑）
   → 统一缩放摆位到 896x1344 的平灰底上，人物偏右、占高 70%。"""
import os, numpy as np
from PIL import Image
import scipy.ndimage as nd
from rembg import remove, new_session
SESS=new_session('isnet-general-use')
W,H=896,1344; BG=(152,154,150)

def clean(src, dst, hfrac=0.70, xfrac=0.60):
    im=Image.open(src).convert('RGBA')
    cut=remove(im, session=SESS, alpha_matting=False)
    a=np.asarray(cut).copy()
    m=a[:,:,3]>80
    lab,n=nd.label(m)
    if n>1:
        sizes=nd.sum(m,lab,range(1,n+1))
        keep=int(np.argmax(sizes))+1
        a[:,:,3]=np.where(lab==keep, a[:,:,3], 0)
    f=Image.fromarray(a)
    b=f.getbbox()
    if not b: return False
    f=f.crop(b)
    s=(H*hfrac)/f.height
    f=f.resize((max(1,int(f.width*s)),int(f.height*s)),Image.LANCZOS)
    bg=Image.new('RGB',(W,H),BG)
    bg.paste(f,(int(W*xfrac)-f.width//2, int(H*(1-hfrac)/2+H*0.04)), f)
    bg.save(dst)
    return True
