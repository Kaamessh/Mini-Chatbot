# serve_gradio.py
import gradio as gr
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel

BASE = "togethercomputer/RedPajama-INCITE-3B"
ADAPTER = "/workspace/lora_output"
device = "cuda" if torch.cuda.is_available() else "cpu"

print("Loading tokenizer and base model (may take time)...")
tokenizer = AutoTokenizer.from_pretrained(BASE)
base = AutoModelForCausalLM.from_pretrained(BASE, device_map="auto", low_cpu_mem_usage=True)
print("Loading LoRA adapter from", ADAPTER)
model = PeftModel.from_pretrained(base, ADAPTER)
model.to(device)
model.eval()

def build_prompt(history, user_msg):
    text = ""
    for u, a in history:
        text += f"### User:\n{u}\n### Assistant:\n{a}\n"
    text += f"### User:\n{user_msg}\n### Assistant:\n"
    return text

def chat(history, user_message, temperature=0.7, max_new_tokens=150):
    prompt = build_prompt(history or [], user_message)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=max_new_tokens, temperature=temperature, do_sample=True)
    text = tokenizer.decode(out[0], skip_special_tokens=True)
    reply = text.split("### Assistant:\n")[-1].strip()
    history = history or []
    history.append((user_message, reply))
    return history, history

with gr.Blocks() as demo:
    gr.Markdown("# RedPajama Chatbot (LoRA)")
    chatbot = gr.Chatbot()
    state = gr.State([])
    txt = gr.Textbox(show_label=False, placeholder="Type a message...", lines=1)
    txt.submit(chat, [state, txt], [chatbot, state])
demo.launch(server_name="0.0.0.0", server_port=7860)
