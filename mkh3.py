# -*- coding: utf-8 -*-
"""MiniMax H3 图生视频：最小链路，直接存帧（不走视频封装）。"""
import json, copy
UNET='minimax_h3_fl2va_pruned_int8_convrot.safetensors'
LORA='minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors'
CLIP='qwen3vl_32b_minimax_h3_int8_convrot.safetensors'   # 4080 用 int8，不用 nvfp4
VVAE='minimax_h3_video_vae_int8_convrot.safetensors'

def length_for(sec, fps=24):
    n=max(5, round(sec*fps))
    return n + (5 - (n % 17)) % 17

def build(jobs, w=768, h=1344, sec=1.5, steps=4, seed0=70001):
    """jobs: [(prefix, image_filename, prompt)]"""
    L=length_for(sec)
    g={
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":UNET,"weight_dtype":"default"}},
 "2":{"class_type":"LoraLoaderModelOnly","inputs":{"lora_name":LORA,"strength_model":1.0,"model":["1",0]}},
 "3":{"class_type":"CLIPLoader","inputs":{"clip_name":CLIP,"type":"minimax","device":"default"}},
 "4":{"class_type":"VAELoader","inputs":{"vae_name":VVAE}},
 "5":{"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
 "6":{"class_type":"BasicScheduler","inputs":{"model":["2",0],"scheduler":"simple","steps":steps,"denoise":1.0}},
    }
    n=100
    for i,(pref,img,prompt) in enumerate(jobs):
        b=n+i*10
        g[str(b)]  ={"class_type":"LoadImage","inputs":{"image":img}}
        g[str(b+1)]={"class_type":"MiniMaxH3ImageToVideo","inputs":{
            "clip":["3",0],"vae":["4",0],"prompt":prompt,
            "width":w,"height":h,"length":L,"first_frame":[str(b),0]}}
        g[str(b+2)]={"class_type":"BasicGuider","inputs":{"model":["2",0],"conditioning":[str(b+1),0]}}
        g[str(b+3)]={"class_type":"RandomNoise","inputs":{"noise_seed":seed0+i*13}}
        g[str(b+4)]={"class_type":"SamplerCustomAdvanced","inputs":{
            "noise":[str(b+3),0],"guider":[str(b+2),0],"sampler":["5",0],
            "sigmas":["6",0],"latent_image":[str(b+1),1]}}
        g[str(b+5)]={"class_type":"VAEDecode","inputs":{"samples":[str(b+4),0],"vae":["4",0]}}
        g[str(b+6)]={"class_type":"SaveImage","inputs":{"images":[str(b+5),0],"filename_prefix":pref}}
    return g, L

def write(path, jobs, **kw):
    g,L=build(jobs,**kw); json.dump(g,open(path,'w',encoding='utf-8')); return L
