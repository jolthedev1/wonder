"""Wonder GPU render worker for RunPod serverless. Contract: gpu/README.md. Not run on a GPU yet: verify at the first deploy.

product: Qwen-Image-Edit-2509 edits from [mockup, plate] into a studio product photograph.
tryon:   with person_image, FASHN VTON v1.5 dresses the person in the garment (from a product render of the mockup);
         without one, Qwen-Image-Edit-2509 makes the on-model photograph directly from [mockup, plate]."""
import base64, io
import runpod
import torch
from PIL import Image

_QWEN = None


def _img(b64): return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


def _out(im):
    buf = io.BytesIO(); im.save(buf, "PNG"); return base64.b64encode(buf.getvalue()).decode()


def qwen():
    global _QWEN
    if _QWEN is None:
        from diffusers import QwenImageEditPlusPipeline
        _QWEN = QwenImageEditPlusPipeline.from_pretrained("Qwen/Qwen-Image-Edit-2509", torch_dtype=torch.bfloat16).to("cuda")
    return _QWEN


def edit(images, prompt, seed=0):
    g = torch.Generator("cuda").manual_seed(int(seed))
    return qwen()(image=images, prompt=prompt, num_inference_steps=40, true_cfg_scale=4.0, generator=g).images[0]


def tryon(person, garment):
    from fashn_vton import TryOnPipeline          # github.com/fashn-AI/fashn-vton-1.5 (installed in the Dockerfile)
    pipe = TryOnPipeline.from_pretrained("fashn-ai/fashn-vton-1.5", device="cuda")
    return pipe(person_image=person, garment_image=garment, category="tops").images[0]


def handler(job):
    i = job["input"]; mock, plate = _img(i["mockup_image"]), _img(i["plate_image"])
    if i.get("task") == "product":
        im = edit([mock, plate], i["prompt"] + " A real studio product photograph of this exact garment; the artwork exactly as in the second image.", i.get("seed", 0))
    elif i.get("person_image"):
        garment = edit([mock, plate], "A flat, evenly lit product photograph of this exact garment on white, artwork exactly as in the second image.", i.get("seed", 0))
        im = tryon(_img(i["person_image"]), garment)
    else:
        im = edit([mock, plate], i["prompt"] + " A person wearing this exact garment; the artwork exactly as in the second image.", i.get("seed", 0))
    return {"image": _out(im)}


runpod.serverless.start({"handler": handler})
