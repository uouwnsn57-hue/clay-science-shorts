"""Minimal ComfyUI HTTP client + Z-Image Turbo graphs (text-to-image and img2img)."""
import json, time, uuid, urllib.request, urllib.error
from pathlib import Path
from common import config

CFG = config()
API = CFG["comfy_url"].rstrip("/")
OUT = Path(CFG["comfy_output_dir"])
INP = Path(CFG["comfy_input_dir"])


def _post(path, data):
    req = urllib.request.Request(API + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(e.read().decode()[:3000])


def _get(path):
    return json.loads(urllib.request.urlopen(API + path).read())


def run(graph, timeout=1800):
    """Queue a graph, wait, return ([output image paths], seconds)."""
    pid = _post("/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})["prompt_id"]
    t0 = time.time()
    while True:
        h = _get(f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                raise RuntimeError(json.dumps(st.get("messages", []))[-3000:])
            if st.get("completed"):
                files = [OUT / f.get("subfolder", "") / f["filename"]
                         for node in h[pid]["outputs"].values() for f in node.get("images", [])]
                return files, time.time() - t0
        if time.time() - t0 > timeout:
            raise TimeoutError(pid)
        time.sleep(2)


def g_zimage(prompt, seed, w=1024, h=1024, prefix="img"):
    z = CFG["zimage"]
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": z["unet"], "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": z["clip"], "type": "lumina2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": z["vae"]}},
        "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3.0}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "6": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["5", 0]}},
        "7": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["4", 0], "positive": ["5", 0], "negative": ["6", 0], "latent_image": ["7", 0],
              "seed": seed, "steps": z.get("steps", 8), "cfg": 1.0, "sampler_name": "res_multistep", "scheduler": "simple", "denoise": 1.0}},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def g_img2img(prompt, image_name, seed, w=768, h=1024, prefix="var", denoise=0.8):
    """Same character, new pose/expression: start from an image in ComfyUI's input folder."""
    g = g_zimage(prompt, seed, w, h, prefix)
    g["20"] = {"class_type": "LoadImage", "inputs": {"image": image_name}}
    g["21"] = {"class_type": "ImageScale", "inputs": {"image": ["20", 0], "upscale_method": "lanczos", "width": w, "height": h, "crop": "center"}}
    g["22"] = {"class_type": "VAEEncode", "inputs": {"pixels": ["21", 0], "vae": ["3", 0]}}
    g["8"]["inputs"]["latent_image"] = ["22", 0]
    g["8"]["inputs"]["denoise"] = denoise
    del g["7"]
    return g
