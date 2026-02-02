from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import torch

MODEL_DIR = "/workspace/merged_fp32_offload"
print("Loading tokenizer and model from", MODEL_DIR)
tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
model = AutoModelForCausalLM.from_pretrained(MODEL_DIR, device_map="auto", torch_dtype=torch.float16)
pipe = pipeline("text-generation", model=model, tokenizer=tokenizer)

app = FastAPI()

# Allow CORS from Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

@app.post("/chat")
def chat(req: ChatRequest):
    result = pipe(req.message, max_new_tokens=200, do_sample=False)[0]["generated_text"]
    return {"response": result}

@app.get("/greeting")
def greeting():
    import datetime
    hour = datetime.datetime.now().hour
    if hour < 12:
        g = "Good Morning"
    elif hour < 18:
        g = "Good Afternoon"
    else:
        g = "Good Evening"
    return {"greeting": g}

class SearchRequest(BaseModel):
    query: str

@app.post("/search")
def search(req: SearchRequest):
    # Placeholder: integrate a real web search API if desired
    return {"results": [
        {"title": "Search feature", "snippet": "Web search is not implemented yet."}
    ]}

class ImageRequest(BaseModel):
    prompt: str

@app.post("/generate-image")
def generate_image(req: ImageRequest):
    # Placeholder: integrate an image generation backend
    return {"status": "not-implemented", "message": "Image generation coming soon."}
