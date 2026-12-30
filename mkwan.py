# -*- coding: utf-8 -*-
"""Wan 2.2 14B I2V 扁平图：高噪 4 步 + 低噪 4 步，Lightning LoRA。"""
HI  = 'wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors'
LO  = 'wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors'
LHI = 'wan22_i2v_lightning_high.safetensors'
LLO = 'wan22_i2v_lightning_low.safetensors'
CLIP= 'umt5_xxl_fp8_e4m3fn_scaled.safetensors'
VAE = 'wan_2.1_vae.safetensors'
NEG = ("色调艳丽, 过曝, 静态, 细节模糊不清, 字幕, 风格, 作品, 画作, 画面, 静止, 整体发灰, 最差质量, "
       "低质量, JPEG压缩残留, 丑陋的, 残缺的, 多余的手指, 画得不好的手部, 画得不好的脸部, 畸形的, "
       "毁容的, 形态畸形的肢体, 手指融合, 静止不动的画面, 杂乱的背景, 三条腿, 背景人很多, 倒着走, "
       "two characters, duplicate person, ghost copy, double exposure, mirror image, extra body")

def base():
    """公共节点；返回 (graph, next_id)。"""
    g = {
      '1': {'class_type':'UNETLoader','inputs':{'unet_name':HI,'weight_dtype':'default'}},
      '2': {'class_type':'LoraLoaderModelOnly','inputs':{'model':['1',0],'lora_name':LHI,'strength_model':1.0}},
      '3': {'class_type':'ModelSamplingSD3','inputs':{'model':['2',0],'shift':8.0}},
      '4': {'class_type':'UNETLoader','inputs':{'unet_name':LO,'weight_dtype':'default'}},
      '5': {'class_type':'LoraLoaderModelOnly','inputs':{'model':['4',0],'lora_name':LLO,'strength_model':1.0}},
      '6': {'class_type':'ModelSamplingSD3','inputs':{'model':['5',0],'shift':8.0}},
      '7': {'class_type':'CLIPLoader','inputs':{'clip_name':CLIP,'type':'wan'}},
      '8': {'class_type':'VAELoader','inputs':{'vae_name':VAE}},
      '9': {'class_type':'CLIPTextEncode','inputs':{'clip':['7',0],'text':NEG}},
    }
    return g, 10

def job(g, nid, image, prompt, w, h, length, seed, prefix):
    """给图里加一段 I2V；image 是 ComfyUI input 目录里的文件名。"""
    s = str(nid)
    p  = str(nid);   g[p]  = {'class_type':'CLIPTextEncode','inputs':{'clip':['7',0],'text':prompt}}
    im = str(nid+1); g[im] = {'class_type':'LoadImage','inputs':{'image':image,'upload':'image'}}
    i2v= str(nid+2); g[i2v]= {'class_type':'WanImageToVideo','inputs':{
            'positive':[p,0],'negative':['9',0],'vae':['8',0],
            'width':w,'height':h,'length':length,'batch_size':1,'start_image':[im,0]}}
    k1 = str(nid+3); g[k1] = {'class_type':'KSamplerAdvanced','inputs':{
            'model':['3',0],'add_noise':'enable','noise_seed':seed,'steps':8,'cfg':1.0,
            'sampler_name':'euler','scheduler':'simple','positive':[i2v,0],'negative':[i2v,1],
            'latent_image':[i2v,2],'start_at_step':0,'end_at_step':4,'return_with_leftover_noise':'enable'}}
    k2 = str(nid+4); g[k2] = {'class_type':'KSamplerAdvanced','inputs':{
            'model':['6',0],'add_noise':'disable','noise_seed':seed,'steps':8,'cfg':1.0,
            'sampler_name':'euler','scheduler':'simple','positive':[i2v,0],'negative':[i2v,1],
            'latent_image':[k1,0],'start_at_step':4,'end_at_step':10000,'return_with_leftover_noise':'disable'}}
    d  = str(nid+5); g[d]  = {'class_type':'VAEDecode','inputs':{'samples':[k2,0],'vae':['8',0]}}
    sv = str(nid+6); g[sv] = {'class_type':'SaveImage','inputs':{'images':[d,0],'filename_prefix':prefix}}
    return nid+7
