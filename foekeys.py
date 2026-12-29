# -*- coding: utf-8 -*-
"""把 146 个敌人名字归到 26 个种族原型上——同一个原型共用一张脸，
   但蛟、蟒、猿不会再是同一张脸。"""
ARCH = {
 # ---- 妖兽 ----
 'ape'      : ['山魈','雪魈','瘴兽'],
 'serpent'  : ['毒蟒','赤链蛇','碧眼老蛟'],
 'dragon'   : ['独角妖蛟','北海妖龙','毒龙','金蛟','蛟'],
 'worm'     : ['冰蚕','蛊虫','蛊母'],
 'brute'    : ['岛上猛兽','猛兽'],
 'merfolk'  : ['鲛人','海妖','池中水怪','水怪'],
 'icefiend' : ['冰妖'],
 'turtle'   : ['玄龟老怪'],
 # ---- 妖禽 ----
 'wasp'     : ['毒蜂','金蚕'],
 'raptor'   : ['海雕','昆仑神鹰','仙禽'],
 'crow'     : ['火鸦'],
 'mistbeast': ['海雾妖','幻兽'],
 # ---- 鬼卒 ----
 'corpse'   : ['尸兵','妖尸谷辰','血奴','蛊人','妖尸'],
 'wraith'   : ['阴魂','寒魄阴魂','血影','瘴鬼','血神子'],
 'phantom'  : ['心魔幻影','心魔','幻影','阵灵','大心魔','混元祖师残魂'],
 'ghostguard':['鬼卒','炼魂鬼卒','魔宫鬼卒','魔宫守卫','鬼舟卒','姬繁'],
 # ---- 剑客 ----
 'bandit'   : ['山贼','擂台打手','水族甲士'],
 'swordmaster':['毛太','雷震掌门','滇西剑客','白阳死士'],
 # ---- 妖道 ----
 'elder'    : ['绿袍老祖','天痴上人','哈哈老祖','烈火祖师','断脉道人'],
 # ---- 邪僧 ----
 'abbot'    : ['轩辕法王','晓月禅师','毒龙尊者','白阳魔君','赤煞护法'],
 # ---- 魔女 ----
 'seductress':['狐魅','艳尸崔盈','赤身魔女','天魔','初凤','幻身宝相'],
 'crone'    : ['鸠盘婆'],
}
# 整类兜底：名字没单列的，按它的 cls 走
CLS_DEFAULT = {'妖兽':'brute','妖禽':'raptor','鬼卒':'ghostguard',
               '剑客':'disciple','妖道':'sorcerer','邪僧':'monk','魔女':'witch'}
NAME2KEY = {}
for k, ns in ARCH.items():
    for n in ns: NAME2KEY[n] = k
KEYS = sorted(set(list(ARCH) + list(CLS_DEFAULT.values())))
def key_for(name, cls):
    return NAME2KEY.get(name) or CLS_DEFAULT.get(cls, 'disciple')
