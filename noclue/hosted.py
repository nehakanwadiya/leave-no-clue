"""Runs the AI model on Hugging Face's free shared graphics card (ZeroGPU). The laptop uses Ollama instead, see model.py."""
import os

import spaces  # this must be imported before torch
import torch
import xgrammar
from transformers import AutoModelForCausalLM, AutoTokenizer, LogitsProcessor

from . import clues
from .protect import protect as protect_steps

MODEL = os.environ.get("NOCLUE_HOSTED_MODEL", "Qwen/Qwen3.5-4B")
# One fixed version, so the model can never change by surprise. space/README.md downloads the same one.
REVISION = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a" if MODEL == "Qwen/Qwen3.5-4B" else None
GPU_SECONDS = 40  # the most one message may use. Visitors without an account get 120 a day.

tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, dtype=torch.bfloat16)
model = model.to("cuda" if torch.cuda.is_available() else "cpu").eval()

WORD_COUNT = model.config.get_text_config().vocab_size
_compiler = xgrammar.GrammarCompiler(xgrammar.TokenizerInfo.from_huggingface(tokenizer, vocab_size=WORD_COUNT))
# Prepared once at the start, because this takes time and does not need the graphics card.
FORMATS = {id(s): _compiler.compile_json_schema(s, any_whitespace=False) for s in (clues.FIND_SCHEMA, clues.GUESS_SCHEMA)}


class OnlyThisFormat(LogitsProcessor):
    """Lets the model pick only words that keep its answer in the asked format, as Ollama does on the laptop."""

    def __init__(self, compiled, prompt_length):
        self.matcher = xgrammar.GrammarMatcher(compiled)
        self.allowed = xgrammar.allocate_token_bitmask(1, WORD_COUNT)
        self.seen = prompt_length

    def __call__(self, input_ids, scores):
        for token in input_ids[0, self.seen:].tolist():
            self.matcher.accept_token(token)
        self.seen = input_ids.shape[1]
        if self.matcher.is_terminated():
            return scores
        self.matcher.fill_next_token_bitmask(self.allowed)
        bits = (self.allowed[0].unsqueeze(-1) >> torch.arange(32, dtype=torch.int32)) & 1
        blocked = bits.flatten()[: scores.shape[-1]] == 0
        return scores.masked_fill(blocked.to(scores.device), float("-inf"))


@torch.inference_mode()
def answer(prompt, schema):
    inputs = tokenizer.apply_chat_template([{"role": "user", "content": prompt}], add_generation_prompt=True, enable_thinking=False,
                                           return_tensors="pt", return_dict=True).to(model.device)
    length = inputs["input_ids"].shape[1]
    out = model.generate(**inputs, max_new_tokens=500, do_sample=False, eos_token_id=tokenizer.eos_token_id, pad_token_id=tokenizer.eos_token_id,
                         logits_processor=[OnlyThisFormat(FORMATS[id(schema)], length)])
    return tokenizer.decode(out[0, length:], skip_special_tokens=True)


@spaces.GPU(duration=GPU_SECONDS)
def protect(text):
    """The same steps as on the laptop, inside one turn on the shared graphics card."""
    yield from protect_steps(text)
