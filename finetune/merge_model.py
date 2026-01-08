import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
import os

# We will use the CPU for merging to avoid any GPU/BitsAndBytes issues
device = "cpu"

base_model_path = "unsloth/Llama-3.2-1B-Instruct"
adapter_path = "finetune/exports/risk_lora_stable"
save_path = "finetune/exports/risk_analyst_merged"

print(f"📦 Loading base model {base_model_path} on {device}...")
model = AutoModelForCausalLM.from_pretrained(
    base_model_path,
    torch_dtype=torch.float16,
    low_cpu_mem_usage=True,
    device_map=device
)

print(f"🩹 Loading adapter {adapter_path}...")
model = PeftModel.from_pretrained(model, adapter_path)

print("🔄 Merging weights...")
model = model.merge_and_unload()

print(f"💾 Saving merged model to {save_path}...")
model.save_pretrained(save_path)

tokenizer = AutoTokenizer.from_pretrained(base_model_path)
tokenizer.save_pretrained(save_path)

print("🏁 Done!")
