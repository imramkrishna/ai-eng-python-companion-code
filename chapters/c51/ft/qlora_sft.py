"""QLoRA: a 4-bit NF4 base model plus a LoRA adapter, trained with TRL.

Needs a CUDA GPU and a downloaded open-weight model; it will not run on a CPU.
"""

import os

import torch
from datasets import load_dataset
from peft import LoraConfig, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
from trl import SFTConfig, SFTTrainer

BASE_MODEL = os.environ["TRIAGE_BASE_MODEL"]  # an open-weight instruct model id

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",  # the NormalFloat code book
    bnb_4bit_use_double_quant=True,  # quantize the per-block scales too
    bnb_4bit_compute_dtype=torch.bfloat16,  # dequantize to bf16 for matmuls
)
tok = AutoTokenizer.from_pretrained(BASE_MODEL)
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL, quantization_config=bnb_config, device_map="auto"
)
model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
print(f"memory footprint: {model.get_memory_footprint() / 2**30:.2f} GiB")

data = load_dataset(
    "json",
    data_files={"train": "data/sft/train.jsonl", "validation": "data/sft/val.jsonl"},
)
peft_config = LoraConfig(
    r=16,
    lora_alpha=32,
    lora_dropout=0.05,
    target_modules="all-linear",
    task_type="CAUSAL_LM",
)
args = SFTConfig(
    output_dir="runs/triage-qlora",
    num_train_epochs=2,
    per_device_train_batch_size=8,
    gradient_accumulation_steps=2,  # effective batch of 16
    learning_rate=2e-4,
    warmup_steps=20,
    bf16=True,
    activation_checkpointing=True,  # recompute activations instead of storing them
    optim="paged_adamw_8bit",  # paged, 8-bit optimizer states
    assistant_only_loss=True,
    max_length=512,
    eval_strategy="steps",
    eval_steps=50,
    logging_steps=25,
    report_to="none",
)
trainer = SFTTrainer(
    model=model,
    args=args,
    train_dataset=data["train"],
    eval_dataset=data["validation"],
    processing_class=tok,
    peft_config=peft_config,
)
trainer.model.print_trainable_parameters()
trainer.train()
trainer.save_model("runs/triage-qlora/adapter")
