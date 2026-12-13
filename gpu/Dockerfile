# Wonder GPU render worker (RunPod serverless). Built by RunPod, never on the Mac. See gpu/README.md.
FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04
RUN pip install --no-cache-dir runpod "diffusers>=0.35" transformers accelerate sentencepiece pillow \
 && pip install --no-cache-dir git+https://github.com/fashn-AI/fashn-vton-1.5
COPY handler.py /handler.py
CMD ["python", "-u", "/handler.py"]
