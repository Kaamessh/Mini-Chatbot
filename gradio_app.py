from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
import gradio as gr

MODEL_PATH = "/workspace/merged_fp32_offload"

print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

print("Loading model...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH,
    device_map="auto",
    torch_dtype="auto"
)

pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer
)

def chat(inp):
    return pipe(
        inp,
        max_new_tokens=150,
        do_sample=False
    )[0]["generated_text"]

gr.Interface(
    fn=chat,
    inputs="text",
    outputs="text",
    title="My RPJ Merged Model"
).launch(server_name="0.0.0.0", server_port=7860)
