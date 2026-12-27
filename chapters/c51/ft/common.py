"""Shared helpers: load chat JSONL, tokenize with assistant-only labels, batch."""

import json
from pathlib import Path

import torch
from transformers import PreTrainedTokenizerBase

IGNORE = -100  # PyTorch's cross-entropy skips label positions set to -100


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.open()]


def encode_sft(tok: PreTrainedTokenizerBase, example: dict) -> dict[str, list[int]]:
    """Token ids plus labels that are IGNORE everywhere except the answer."""
    enc = tok.apply_chat_template(
        example["messages"],
        tokenize=True,
        return_dict=True,
        return_assistant_tokens_mask=True,
    )
    ids, mask = enc["input_ids"], enc["assistant_masks"]
    labels = [i if m else IGNORE for i, m in zip(ids, mask)]
    return {"input_ids": ids, "labels": labels}


def collate(rows: list[dict], pad_id: int) -> dict[str, torch.Tensor]:
    """Right-pad a list of encoded rows into tensors."""
    width = max(len(r["input_ids"]) for r in rows)
    ids, labels, attn = [], [], []
    for r in rows:
        pad = width - len(r["input_ids"])
        ids.append(r["input_ids"] + [pad_id] * pad)
        labels.append(r["labels"] + [IGNORE] * pad)
        attn.append([1] * len(r["input_ids"]) + [0] * pad)
    return {
        "input_ids": torch.tensor(ids),
        "labels": torch.tensor(labels),
        "attention_mask": torch.tensor(attn),
    }
