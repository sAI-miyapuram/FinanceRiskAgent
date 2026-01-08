"""
Refined Stable Fine-Tuning Script.
Uses pre-formatted text field for maximum compatibility with TRL.
"""
import sys
import os
import torch
import json
from datasets import Dataset
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig, TrainingArguments
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer

print("--- STARTING REFINED SCRIPT ---")

try:
    # 1. Configuration
    model_id = "unsloth/Llama-3.2-1B-instruct-bnb-4bit"
    dataset_path = "finetune/data/risk_analysis_train.jsonl"
    output_dir = "finetune/exports/risk_lora_stable"

    # 2. Load Model & Tokenizer
    print("🚀 Loading model and tokenizer...")
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_use_double_quant=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16
    )
    
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        device_map="auto",
        trust_remote_code=True,
        quantization_config=bnb_config
    )
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    # 3. Prepare for LoRA
    model = prepare_model_for_kbit_training(model)
    config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM"
    )
    model = get_peft_model(model, config)

    # 4. Prepare Dataset (Pre-format into 'text' column)
    print("🧹 Preparing dataset...")
    valid_samples = []
    with open(dataset_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                s = json.loads(line)
                text = f"### Instruction:\n{s['instruction']}\n\n### Input:\n{s['input']}\n\n### Response:\n{s['output']}"
                valid_samples.append({"text": text})
            except: continue
    
    train_dataset = Dataset.from_list(valid_samples)
    print(f"✅ Samples: {len(train_dataset)}")

    # 5. Training
    args = TrainingArguments(
        output_dir=output_dir,
        max_steps=50,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=4,
        learning_rate=2e-4,
        fp16=True,
        logging_steps=1,
        save_strategy="no",
        report_to="none"
    )

    trainer = SFTTrainer(
        model=model,
        train_dataset=train_dataset,
        dataset_text_field="text",
        args=args,
        max_seq_length=1024,
    )

    print("⚡ Training starting...")
    trainer.train()

    # 6. Save
    print(f"💾 Saving to {output_dir}...")
    model.save_pretrained(output_dir)
    print("🏁 FINISHED SUCCESSFULLY")

except Exception as e:
    import traceback
    print(f"\n❌ ERR: {e}")
    traceback.print_exc()
