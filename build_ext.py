# -*- coding: utf-8 -*-
"""外链版：动作图拆成独立文件按需加载，省掉 base64 的 33% 虚胖。
   产出 dist/index.html + dist/vid/<key>.webp"""
VQ=__import__('time').strftime('%m%d%H%M')
import os, io, json, base64, shutil
SRC='index.html'; OUT='dist'
html=io.open(SRC,encoding='utf-8').read()
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT+'/vid')
meta=json.load(open('vid_meta.json',encoding='utf-8'))
n=0; saved=0
for k in meta:
    p='vidsheet/%s.webp'%k
    if not os.path.exists(p):continue
    url='data:image/webp;base64,'+base64.b64encode(open(p,'rb').read()).decode()
    if url not in html: continue
    rel='vid/%s.webp?v=%s'%(k,VQ)
    html=html.replace('"'+url+'"','"'+rel+'"'); shutil.copy(p, OUT+'/'+rel.split('?')[0])
    n+=1; saved+=len(url)-len(rel)

# 法宝图标也拆出去：iPhone 上 Safari 内存紧张会把内嵌 base64 解码后的图丢掉，变成空框
os.makedirs(OUT+'/ico', exist_ok=True)
ni=0
for i in range(400):
    q='itemweb/%03d.webp'%i
    if not os.path.exists(q): continue
    url='data:image/webp;base64,'+base64.b64encode(open(q,'rb').read()).decode()
    if url not in html: continue
    rel='ico/%03d.webp?v=%s'%(i,VQ)
    html=html.replace('"'+url+'"','"'+rel+'"')
    html=html.replace("'"+url+"'","'"+rel+"'")
    shutil.copy(q, OUT+'/'+rel.split('?')[0])
    ni+=1; saved+=len(url)-len(rel)

io.open(OUT+'/index.html','w',encoding='utf-8').write(html)
print('%d sheets + %d icons externalised, index.html %.2f MB (saved %.2f MB)'%(n,ni,len(html)/1048576,saved/1048576))
