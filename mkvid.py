# -*- coding: utf-8 -*-
"""Wan 2.2 I2V 14B + Lightning：一个角色一个动作一条片子。"""
import json, io
NEG=("still, static, frozen, motionless, camera pan, camera zoom, camera move, dolly, "
     "the character walks out of frame, character shrinks, changing clothes, changing face, "
     "changing colours, morphing, blurry, deformed hands, extra limbs, extra weapons, "
     "text, watermark, background scenery, landscape, 3d render")
TAIL=", painted anime illustration, plain pale flat background, locked-off camera on a tripod, the figure stays the same size and stays centred"
ACT={
 'atk':("{S} steps forward onto the front foot and swings the weapon down hard in one fast diagonal "
        "slash from high on the right to low on the left, then holds the finish with the blade out "
        "to the side. Sleeves and long hair stream behind the blade."),
 'cst':("{S} plants both feet, raises both hands in front of the chest and holds them there as a "
        "glow gathers between the palms, robe and hair lifting slowly in the rising air."),
 'grd':("{S} braces, drops the weight low, and brings the weapon up across the body to block, "
        "shoulders turned in behind it, robe snapping as it takes the hit."),
 'ddg':("{S} twists sharply to one side and steps back out of the way in one quick evasion, "
        "torso leaning away, sleeves and hair whipping across."),
 'idle':("{S} stands at rest and breathes, chest rising and falling slightly, the robe hem and the "
        "long hair drifting a little in the wind. Almost no other movement."),
}
def build(src_png, prefix, subject, acts=None, length=41, seed=55001, w=480, h=640):
    g={
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":"wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors","weight_dtype":"default"}},
 "2":{"class_type":"LoraLoaderModelOnly","inputs":{"lora_name":"wan22_i2v_lightning_high.safetensors","strength_model":1.0,"model":["1",0]}},
 "3":{"class_type":"ModelSamplingSD3","inputs":{"shift":8.0,"model":["2",0]}},
 "4":{"class_type":"UNETLoader","inputs":{"unet_name":"wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors","weight_dtype":"default"}},
 "5":{"class_type":"LoraLoaderModelOnly","inputs":{"lora_name":"wan22_i2v_lightning_low.safetensors","strength_model":1.0,"model":["4",0]}},
 "6":{"class_type":"ModelSamplingSD3","inputs":{"shift":8.0,"model":["5",0]}},
 "7":{"class_type":"CLIPLoader","inputs":{"clip_name":"umt5_xxl_fp8_e4m3fn_scaled.safetensors","type":"wan","device":"default"}},
 "8":{"class_type":"VAELoader","inputs":{"vae_name":"wan_2.1_vae.safetensors"}},
 "9":{"class_type":"LoadImage","inputs":{"image":src_png}},
 "11":{"class_type":"CLIPTextEncode","inputs":{"clip":["7",0],"text":NEG}},
 "12":{"class_type":"ImageScale","inputs":{"image":["9",0],"upscale_method":"lanczos","width":w,"height":h,"crop":"center"}}}
    n=100
    for i,a in enumerate(acts or list(ACT)):
        p,iv,k1,k2,d,s=[str(n+j) for j in range(6)]; n+=10
        g[p]={"class_type":"CLIPTextEncode","inputs":{"clip":["7",0],"text":ACT[a].format(S=subject)+TAIL}}
        g[iv]={"class_type":"WanImageToVideo","inputs":{"positive":[p,0],"negative":["11",0],"vae":["8",0],
               "width":w,"height":h,"length":length,"batch_size":1,"start_image":["12",0]}}
        g[k1]={"class_type":"KSamplerAdvanced","inputs":{"model":["3",0],"add_noise":"enable","noise_seed":seed+i*37,
               "steps":4,"cfg":1.0,"sampler_name":"euler","scheduler":"simple",
               "positive":[iv,0],"negative":[iv,1],"latent_image":[iv,2],
               "start_at_step":0,"end_at_step":2,"return_with_leftover_noise":"enable"}}
        g[k2]={"class_type":"KSamplerAdvanced","inputs":{"model":["6",0],"add_noise":"disable","noise_seed":0,
               "steps":4,"cfg":1.0,"sampler_name":"euler","scheduler":"simple",
               "positive":[iv,0],"negative":[iv,1],"latent_image":[k1,0],
               "start_at_step":2,"end_at_step":10000,"return_with_leftover_noise":"disable"}}
        g[d]={"class_type":"VAEDecode","inputs":{"samples":[k2,0],"vae":["8",0]}}
        g[s]={"class_type":"SaveAnimatedWEBP","inputs":{"images":[d,0],"filename_prefix":"%s_%s"%(prefix,a),
              "fps":16.0,"lossless":False,"quality":90,"method":"default"}}
    return g
def write(path, *a, **kw):
    io.open(path,'w',encoding='utf-8').write(json.dumps(build(*a,**kw),ensure_ascii=False))
