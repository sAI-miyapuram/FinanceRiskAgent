import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

model_id = "unsloth/Llama-3.2-1B-instruct-bnb-4bit"
adapter_id = "finetune/exports/risk_lora_stable"

print("🚀 Loading fine-tuned model for validation...")
model = AutoModelForCausalLM.from_pretrained(model_id, device_map="auto")
model = PeftModel.from_pretrained(model, adapter_id)
tokenizer = AutoTokenizer.from_pretrained(model_id)

prompt = """### Instruction:
Analyze the financial risks in the provided SEC evidence for Legal:

In March 2024, the Commission announced that it had opened a formal noncompliance investigation against the Company under Article 5(4) of the EU DMA. On April 23, 2025, the Commission fined the Company €500 million.

### Input:
Legal Risk Assessment

### Response:
"""

inputs = tokenizer(prompt, return_tensors="pt").to("cuda")
print("🔥 Generating...")
with torch.no_grad():
    outputs = model.generate(**inputs, max_new_tokens=200)

print("\n--- MODEL OUTPUT ---")
print(tokenizer.decode(outputs[0], skip_special_tokens=True))
print("--------------------")
