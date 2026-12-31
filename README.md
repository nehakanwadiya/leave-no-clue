# Leave No Clue

Ask a chatbot anything without telling it who you are. Leave No Clue hides your private details first. It swaps private words for labels such as `[place]`, `[age]` and `[phone no]`, then a second AI step tries to guess who wrote the message. If it still can, more words are hidden.

It understands English, Hindi and Hinglish. This is an early version with two parts:

| Part | What it is for |
|---|---|
| **[Browser extension](extension/README.md)** | For everyday use. It hides your details by itself when you press Send in ChatGPT. Nothing leaves your browser. |
| **Website** | A demo you can try without installing anything. It adds the AI steps: find clues, guess who wrote it, hide more. |

![The extension hid four details before the message was sent](extension/docs/card.png)

## How the website works
1. **Plain code** hides phone numbers, UPI IDs, Aadhaar, PAN, emails and more. The AI never sees these.
2. **The guesser** says which city, age and work it can tell.
3. **The finder** points at names, places, companies and ages. Plain code checks each one and swaps it for a label. The AI never rewrites your words.
4. **The guesser tries again.** If it still knows, one more round runs.

## Run the website
It runs on a laptop with Ollama, or on Hugging Face's free shared graphics card. You need Python 3.12 and [Ollama](https://ollama.com) with `qwen3.5:4b`.

```
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:7860

## Test it
`python -m pytest` runs the code tests, with no AI needed. `python -m evals.app_test.check` runs the messages through the real AI. Scores are in [evals/app_test/RESULTS.md](evals/app_test/RESULTS.md).

## Automatic release
[extension.yml](.github/workflows/extension.yml) tests the extension in a real browser, and a version tag puts a zip on the Releases page. [release.yml](.github/workflows/release.yml) tests every change to the website. A change on `main` goes to Hugging Face only if all tests pass, and then a check waits for the new version to start. No secret key is stored, because Hugging Face trusts the workflow itself.

The tests also run the online version with a tiny fake model that has random weights, so they need no graphics card. To see that version on a laptop, run `python -m release.preview`.

## Limits
No tool can promise to hide everything. Please use made-up details, and read the result before you use it.
