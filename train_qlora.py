# train_qlora.py (complete, debug-ready)
import os
import json
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
import torch

# ----------------- EDIT / CONFIG -----------------
# local model path (downloaded to container previously)
MODEL_NAME = "/workspace/redpajama_model"

TRAIN_FILE = "/workspace/data/train.jsonl"
VAL_FILE = "/workspace/data/val.jsonl"
OUTPUT_DIR = "/workspace/lora_output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Debug subset toggle: set True to run a very short test (fast), False for full training
DEBUG_SUBSET = True
DEBUG_TRAIN_SIZE = 8
DEBUG_VAL_SIZE = 2

# tokenization lengths
MAX_INPUT_LENGTH = 512
MAX_RESPONSE_LENGTH = 256
MAX_TOTAL_LENGTH = MAX_INPUT_LENGTH + MAX_RESPONSE_LENGTH

# LoRA/PEFT config (tweak r/lora_alpha if needed)
LORA_R = 8
LORA_ALPHA = 32
LORA_DROPOUT = 0.05

# training hyperparams (change as needed)
PER_DEVICE_BATCH_SIZE = 1
GRAD_ACCUM_STEPS = 16
NUM_EPOCHS = 1
LEARNING_RATE = 2e-4

# ----------------- END CONFIG -----------------

print("Loading tokenizer from", MODEL_NAME)
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)

# Ensure pad token exists
if tokenizer.pad_token_id is None:
    print("No pad token found — adding pad token as eos_token")
    tokenizer.add_special_tokens({"pad_token": tokenizer.eos_token})
    print("Added pad token id:", tokenizer.pad_token_id)

# ----------------- load jsonl -> list -----------------
def load_jsonl(path):
    out = []
    if not os.path.exists(path):
        raise FileNotFoundError(f"Training file not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            j = json.loads(line)
            instr = j.get("instruction", "").strip()
            outp = j.get("output", "").strip()
            if instr and outp:
                out.append({"instruction": instr, "input": j.get("input", ""), "output": outp})
    return out

print("Loading train/val files...")
train_list = load_jsonl(TRAIN_FILE)
val_list = load_jsonl(VAL_FILE)
print("Train size:", len(train_list), "Val size:", len(val_list))

# ----------------- HF Dataset objects -----------------
ds_train = Dataset.from_list(train_list)
ds_val = Dataset.from_list(val_list)

# ----------------- prompt builder -----------------
def make_prompt(instruction, inp):
    return f"### Instruction:\n{instruction}\n### Input:\n{inp}\n### Response:\n"

# ----------------- tokenization function (batched) -----------------
def tokenize_batch(batch):
    # batch contains lists: batch["instruction"], batch["input"], batch["output"]
    prompts = [make_prompt(i, inp) for i, inp in zip(batch["instruction"], batch["input"])]
    responses = batch["output"]

    # tokenize prompt only
    prompt_tokens = tokenizer(prompts, truncation=True, max_length=MAX_INPUT_LENGTH, padding=False)
    # full text = prompt + response (we'll mask prompt portion in labels)
    full_texts = [p + r for p, r in zip(prompts, responses)]
    full_tokens = tokenizer(full_texts, truncation=True, max_length=MAX_TOTAL_LENGTH, padding=False)

    input_ids_list = []
    labels_list = []

    for p_ids, f_ids in zip(prompt_tokens["input_ids"], full_tokens["input_ids"]):
        prompt_len = len(p_ids)
        input_ids = f_ids
        labels = f_ids.copy()
        # mask prompt tokens in labels
        for i in range(min(prompt_len, len(labels))):
            labels[i] = -100
        input_ids_list.append(input_ids)
        labels_list.append(labels)

    return {"input_ids": input_ids_list, "labels": labels_list}

print("Tokenizing datasets (batched) ...")
ds_train = ds_train.map(tokenize_batch, batched=True, remove_columns=ds_train.column_names)
ds_val = ds_val.map(tokenize_batch, batched=True, remove_columns=ds_val.column_names)

# ----------------- DEBUG subset (very small) -----------------
if DEBUG_SUBSET:
    print("DEBUG_SUBSET is ON — shrinking datasets for a fast test.")
    ds_train = ds_train.select(range(min(DEBUG_TRAIN_SIZE, len(ds_train))))
    ds_val = ds_val.select(range(min(DEBUG_VAL_SIZE, len(ds_val))))
    print("Debug subset sizes:", len(ds_train), len(ds_val))

# ----------------- data collator: pads inputs and labels, masks label pads -----------------
def collate_fn(features):
    # features: list of {"input_ids": [...], "labels": [...]}
    input_ids = [f["input_ids"] for f in features]
    labels = [f["labels"] for f in features]
    batch = tokenizer.pad({"input_ids": input_ids, "labels": labels}, padding=True, return_tensors="pt")
    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else tokenizer.eos_token_id
    batch["labels"][batch["labels"] == pad_id] = -100
    return batch

# ----------------- load model (4-bit) -----------------
print("Loading model from", MODEL_NAME, "in 4-bit (bitsandbytes) ...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    load_in_4bit=True,
    device_map="auto",
)

# If we added tokens to tokenizer earlier, resize embeddings
try:
    model.resize_token_embeddings(len(tokenizer))
except Exception as e:
    # resizing can be problematic for some quantized models; print warning but continue
    print("Warning: model.resize_token_embeddings failed or not needed:", e)

# prepare for k-bit training
model = prepare_model_for_kbit_training(model)

# ----------------- LoRA config (target modules tuned for GPT-NeoX) -----------------
lora_config = LoraConfig(
    r=LORA_R,
    lora_alpha=LORA_ALPHA,
    target_modules=["query_key_value", "dense"],
    lora_dropout=LORA_DROPOUT,
    bias="none",
    task_type="CAUSAL_LM",
)

print("Applying LoRA PEFT to base model ...")
model = get_peft_model(model, lora_config)

# ----------------- training arguments -----------------
training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    per_device_train_batch_size=PER_DEVICE_BATCH_SIZE,
    gradient_accumulation_steps=GRAD_ACCUM_STEPS,
    num_train_epochs=NUM_EPOCHS,
    learning_rate=LEARNING_RATE,
    fp16=True,
    logging_steps=50,
    save_total_limit=2,
    optim="paged_adamw_8bit",
    remove_unused_columns=False,
)

# ----------------- Trainer -----------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=ds_train,
    eval_dataset=ds_val,
    data_collator=collate_fn,
    tokenizer=tokenizer,
)

# ----------------- train -----------------
print("Starting training (DEBUG_SUBSET={}):".format(DEBUG_SUBSET))
trainer.train()

# ----------------- save adapter + tokenizer -----------------
print("Saving LoRA adapter and tokenizer to", OUTPUT_DIR)
model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print("Saved to", OUTPUT_DIR)
