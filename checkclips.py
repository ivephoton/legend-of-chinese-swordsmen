# -*- coding: utf-8 -*-
"""打包前的守门：每段动作的逐帧抖动必须小，否则播出来就是人在跳。
   （历史教训：翻转时按 9 等分切了 6 帧的条带，把帧切碎了。）"""
import sys, glob, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stabilize import jitter
# 真实大动作（下蹲、侧步）本来就会动，这里只抓帧被切碎那种灾难性错位
LIM = {'foot': 14.0, 'cx': 30.0, 'h': 42.0}   # 披风摆动本来就会改变外廓高度
def run(root='.'):
    M = json.load(open(os.path.join(root,'vid_meta.json'), encoding='utf-8'))
    bad = []
    for p in sorted(glob.glob(os.path.join(root,'vidweb','*.webp'))):
        key, act = os.path.basename(p)[:-5].split('_')
        j = jitter(p, n=M[key]['n'].get(act, 9))
        if not j: continue
        if j[0] > LIM['foot'] or j[1] > LIM['cx'] or j[2] > LIM['h']:
            bad.append((os.path.basename(p)[:-5], j))
    return bad
if __name__ == '__main__':
    b = run(os.path.dirname(os.path.abspath(__file__)))
    print('抖动超标 %d 段' % len(b))
    for n, j in b[:20]: print('  ', n, j)
    sys.exit(1 if b else 0)
