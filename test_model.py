from transformers import AutoTokenizer, AutoModelForCausalLM
import torch

model_path = "merged_redpajama"  # folder name inside C:\rpj-chatbot

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(model_path)

print("Loading model...")
model = AutoModelForCausalLM.from_pretrained(
    model_path, 
    torch_dtype=torch.float16,
    device_map="auto"
)

prompt = """### Instruction:
Explain reinforcement learning in simple words.

### Response:
"""

inputs = tokenizer(prompt, return_tensors="pt").to(model.device)

print("Generating text...")
output = model.generate(
    **inputs,
    max_new_tokens=120,
    do_sample=True,
    temperature=0.7
)

print("\n--- OUTPUT ---\n")
print(tokenizer.decode(output[0], skip_special_tokens=True))
