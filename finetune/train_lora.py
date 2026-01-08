"""
Template for fine-tuning via Unsloth.
This script is designed to be run on a GPU (local or Google Colab).
"""

try:
    from unsloth import FastLanguageModel
    import torch
    from trl import SFTTrainer
    from transformers import TrainingArguments
    from datasets import load_dataset
except ImportError:
    print("❌ unsloth not found. Please install via: pip install unsloth")
    # Exit or provide instructions
    exit(1)

# 1. Configuration
model_name = "unsloth/llama-3-8b-bnb-4bit" # Or llama-3.2-1b-bnb-4bit
max_seq_length = 2048
load_in_4bit = True

# 2. Load Model & Tokenizer
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name = model_name,
    max_seq_length = max_seq_length,
    load_in_4bit = load_in_4bit,
)

# 3. Add LoRA Adapters
model = FastLanguageModel.get_peft_model(
    model,
    r = 16, # Rank
    target_modules = ["q_proj", "k_proj", "v_proj", "o_proj",
                      "gate_proj", "up_proj", "down_proj",],
    lora_alpha = 16,
    lora_dropout = 0,
    bias = "none",
    use_gradient_checkpointing = "unsloth",
    random_state = 3407,
)

# 4. Prepare Dataset
def formatting_prompts_func(examples):
    instructions = examples["instruction"]
    inputs       = examples["input"]
    outputs      = examples["output"]
    texts = []
    for instruction, input, output in zip(instructions, inputs, outputs):
        text = f"### Instruction:\n{instruction}\n\n### Input:\n{input}\n\n### Response:\n{output}"
        texts.append(text)
    return { "text" : texts, }

dataset = load_dataset("json", data_files={"train": "finetune/data/risk_analysis_train.jsonl"}, split="train")
dataset = dataset.map(formatting_prompts_func, batched = True,)

# 5. Initialize Trainer
trainer = SFTTrainer(
    model = model,
    train_dataset = dataset,
    dataset_text_field = "text",
    max_seq_length = max_seq_length,
    args = TrainingArguments(
        per_device_train_batch_size = 2,
        gradient_accumulation_steps = 4,
        warmup_steps = 5,
        max_steps = 60, # Small run to start
        learning_rate = 2e-4,
        fp16 = not torch.cuda.is_bf16_supported(),
        bf16 = torch.cuda.is_bf16_supported(),
        logging_steps = 1,
        output_dir = "finetune/exports",
    ),
)

# 6. Train
print("🚀 Starting Training...")
trainer.train()

# 7. Save
print("💾 Saving LoRA adapter...")
model.save_pretrained_lora("finetune/exports/risk_lora_model")
tokenizer.save_pretrained("finetune/exports/risk_lora_model")

print("✅ Fine-tuning complete! Use 'scripts/test_e2e.py' to evaluate the new model.")
