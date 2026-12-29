# -*- coding: utf-8 -*-
"""五段动作的提示词。共同约束：朝左、相机不动、全身和武器始终在框内、脚不离原地。"""
BASE=("Static camera, no camera movement, no zoom, no cuts. The whole body and the whole weapon stay "
      "inside the frame at all times. The feet stay on the same spot on the ground; the character does "
      "not walk across the frame. Same character, same costume, same weapon as the picture. "
      "Plain flat grey background, painted Chinese fantasy illustration style, no text, no subtitles.")
SIDE=("The character from the picture, seen in a three-quarter side view facing the LEFT edge of the "
      "frame, head and gaze toward the LEFT throughout. ")
ACTS={
 'idle':SIDE+("They hold a calm ready fighting stance and breathe; robe, sleeves and hair sway gently; "
              "the weight shifts a little from one foot to the other. A small, quiet, loopable motion. ")+BASE,
 'atk': SIDE+("They plant the front foot and strike at an unseen enemy on the LEFT with their weapon in "
              "one fast committed swing, then pull back into the ready stance. ")+BASE,
 'cst': SIDE+("They raise one hand and gather spirit energy, sleeve billowing, fingers forming a seal, "
              "then push the palm forward toward the LEFT and hold the casting pose. ")+BASE,
 'grd': SIDE+("They brace and bring the weapon or forearm up across the body to block a blow coming from "
              "the LEFT, shoulders turning in, leaning back a little, then straighten up again. ")+BASE,
 'ddg':SIDE+("They twist and lean sharply back and to the RIGHT to slip past an attack coming from the "
             "LEFT, robe and hair whipping, then recover the stance. ")+BASE,
}
