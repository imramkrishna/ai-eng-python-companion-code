"""The same LoRA fine-tune with TRL's SFTTrainer (runs on CPU with the tiny model)."""

from datasets import load_dataset
from peft import LoraConfig
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

tok = AutoTokenizer.from_pretrained("artifacts/base")
model = AutoModelForCausalLM.from_pretrained("artifacts/base")
data = load_dataset(
    "json",
    data_files={"train": "data/sft/train.jsonl", "validation": "data/sft/val.jsonl"},
)

peft_config = LoraConfig(
    r=8,
    lora_alpha=16,
    lora_dropout=0.05,
    target_modules="all-linear",
    modules_to_save=["lm_head"],
    task_type="CAUSAL_LM",
)
args = SFTConfig(
    output_dir="runs/triage-sft",
    max_steps=150,
    per_device_train_batch_size=16,
    learning_rate=5e-3,
    lr_scheduler_type="linear",
    warmup_steps=20,
    assistant_only_loss=True,  # needs {% generation %} in the chat template
    max_length=128,
    eval_strategy="steps",
    eval_steps=50,
    logging_steps=50,
    save_strategy="no",
    report_to="none",
    use_cpu=True,
    disable_tqdm=True,
    seed=51,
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
for log in trainer.state.log_history:
    if "eval_loss" in log:
        print(
            f"step {log['step']:>3}  eval_loss {log['eval_loss']:.4f}  "
            f"token_acc {log['eval_mean_token_accuracy']:.3f}"
        )
trainer.save_model("runs/triage-sft/adapter")  # saves only the adapter
