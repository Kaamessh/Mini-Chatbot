import os, threading, json, time
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from transformers import AutoTokenizer, AutoModelForCausalLM, TextIteratorStreamer
import torch

MODEL_DIR = os.environ.get("MODEL_DIR", "/workspace/merged_fp32_offload")

print("Loading tokenizer and model from", MODEL_DIR)
tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)

# load model with device_map so GPU is used if available
model = AutoModelForCausalLM.from_pretrained(MODEL_DIR, device_map="auto", torch_dtype=torch.float16)
model.eval()

app = FastAPI(title="RPJ Chat Stream API")

def stream_text(prompt, do_sample=False, temperature=0.7, max_new_tokens=150):
    # Create streamer that yields tokens as they are generated
    streamer = TextIteratorStreamer(tokenizer, skip_prompt=True, skip_special_tokens=True)
    # prepare inputs on the model device
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    gen_kwargs = dict(
        input_ids=inputs.input_ids,
        attention_mask=inputs.get("attention_mask", None),
        streamer=streamer,
        do_sample=do_sample,
        temperature=temperature,
        max_new_tokens=max_new_tokens,
    )

    # run generate in a background thread (generate will push tokens into streamer)
    def run():
        try:
            model.generate(**gen_kwargs)
        except Exception as e:
            # if generation fails, push an error chunk then finish
            streamer.put("<<GENERATION_ERROR:%s>>" % str(e))

    t = threading.Thread(target=run, daemon=True)
    t.start()

    # SSE: yield JSON messages with field "text", final message contains {"done": true}
    for chunk in streamer:
        # chunk is a substring; send as JSON line
        payload = {"text": chunk}
        yield f"data: {json.dumps(payload)}\n\n"
    yield f"data: {json.dumps({'done': True})}\n\n"

@app.post("/stream")
async def stream_endpoint(request: Request):
    """
    POST JSON:
      {"prompt": "<text>", "temperature":0.7, "max_new_tokens":120, "do_sample": false}
    Returns: server-sent events (text/event-stream) streaming tokens as `{"text":"..."}` lines.
    """
    body = await request.json()
    prompt = body.get("prompt", "")
    temperature = float(body.get("temperature", 0.7))
    max_new_tokens = int(body.get("max_new_tokens", 150))
    do_sample = bool(body.get("do_sample", False))

    return StreamingResponse(
        stream_text(prompt, do_sample=do_sample, temperature=temperature, max_new_tokens=max_new_tokens),
        media_type="text/event-stream",
    )

@app.get("/")
def root():
    return {"status":"ok"}
