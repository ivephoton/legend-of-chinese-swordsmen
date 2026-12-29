# -*- coding: utf-8 -*-
"""Qwen-Image 文生图：共用加载器，一张工作流里串若干条采样链。"""
import json, io, os
UNET='qwen_image_2512_fp8_e4m3fn.safetensors'
LORA='Qwen-Image-2512-Lightning-4steps-V1.0-fp32.safetensors'
CLIP='qwen_2.5_vl_7b_fp8_scaled.safetensors'
VAE ='qwen_image_vae.safetensors'

def build(jobs, w, h, neg, seed0=900001):
    """jobs: [(prefix, prompt)]"""
    g={
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":UNET,"weight_dtype":"default"}},
 "2":{"class_type":"LoraLoaderModelOnly","inputs":{"lora_name":LORA,"strength_model":1.0,"model":["1",0]}},
 "3":{"class_type":"ModelSamplingAuraFlow","inputs":{"shift":3.1,"model":["2",0]}},
 "4":{"class_type":"CLIPLoader","inputs":{"clip_name":CLIP,"type":"qwen_image","device":"default"}},
 "5":{"class_type":"VAELoader","inputs":{"vae_name":VAE}},
 "6":{"class_type":"CLIPTextEncode","inputs":{"clip":["4",0],"text":neg}},
 "7":{"class_type":"EmptySD3LatentImage","inputs":{"width":w,"height":h,"batch_size":1}}}
    n=100
    for i,(pref,prompt) in enumerate(jobs):
        p,s,d,v=str(n),str(n+1),str(n+2),str(n+3); n+=10
        g[p]={"class_type":"CLIPTextEncode","inputs":{"clip":["4",0],"text":prompt}}
        g[s]={"class_type":"KSampler","inputs":{"model":["3",0],"seed":seed0+i*17,"steps":4,"cfg":1.0,
              "sampler_name":"euler","scheduler":"simple","positive":[p,0],"negative":["6",0],
              "latent_image":["7",0],"denoise":1.0}}
        g[d]={"class_type":"VAEDecode","inputs":{"samples":[s,0],"vae":["5",0]}}
        g[v]={"class_type":"SaveImage","inputs":{"images":[d,0],"filename_prefix":pref}}
    return g

def write(path, jobs, w, h, neg, seed0=900001):
    io.open(path,'w',encoding='utf-8').write(json.dumps(build(jobs,w,h,neg,seed0),ensure_ascii=False))
