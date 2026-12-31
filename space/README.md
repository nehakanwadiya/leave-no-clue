---
title: Leave No Clue
emoji: 🕶️
colorFrom: yellow
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
python_version: 3.12.12
app_file: app.py
short_description: Ask AI anything without telling it who you are
models:
  - Qwen/Qwen3.5-4B
preload_from_hub:
  - Qwen/Qwen3.5-4B config.json,tokenizer.json,tokenizer_config.json,chat_template.jinja,vocab.json,merges.txt,model.safetensors.index.json,model.safetensors-00001-of-00002.safetensors,model.safetensors-00002-of-00002.safetensors 851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a
---

# Leave No Clue

Paste a message in English, Hindi or Hinglish. Leave No Clue swaps private words for labels such as `[place]` and `[age]`, then checks if an AI can still guess who you are.

This is a test version. Please use made-up details. No tool can promise to hide everything, so read the result before you use it.
