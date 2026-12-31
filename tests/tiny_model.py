"""Makes a tiny fake Qwen3.5 with random weights, in the same file layout as the real one. It talks nonsense, but it lets us
test loading, answer format and the whole website without a 9 GB download. Usage: python tests/tiny_model.py FOLDER"""
import json
import sys

import torch
from huggingface_hub import hf_hub_download
from transformers import AutoTokenizer, Qwen3_5Config, Qwen3_5ForConditionalGeneration

REAL, REVISION = "Qwen/Qwen3.5-4B", "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"


def make(folder):
    with open(hf_hub_download(REAL, "config.json", revision=REVISION), encoding="utf-8") as f:
        config = json.load(f)
    config["text_config"].update(hidden_size=32, intermediate_size=64, num_hidden_layers=4, layer_types=config["text_config"]["layer_types"][:4],
                                 num_attention_heads=2, num_key_value_heads=1, linear_num_key_heads=2, linear_num_value_heads=4,
                                 linear_key_head_dim=16, linear_value_head_dim=16)
    config["vision_config"].update(depth=1, hidden_size=32, intermediate_size=64, num_heads=2, out_hidden_size=32)
    torch.manual_seed(0)
    Qwen3_5ForConditionalGeneration(Qwen3_5Config(**config)).to(torch.bfloat16).save_pretrained(folder)
    AutoTokenizer.from_pretrained(REAL, revision=REVISION).save_pretrained(folder)


if __name__ == "__main__":
    make(sys.argv[1])
