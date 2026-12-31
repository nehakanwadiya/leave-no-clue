# Step 1 results

30 December 2026. Model: Qwen3.5-4B (3.3 GB), running on this laptop. All messages are made up.

## Scores

| | Run 1: 30 messages | Run 2: same 30 | Run 2: 15 new (the fair test) |
|---|---|---|---|
| Sensible guesses | 24 (target 20) | 26 (target 20) | **11 (target 10)** |
| Meaning kept, marked by hand | 25 (target 26) | 25 (target 26) | **13 (target 13)** |
| Safe messages with a clue left | 7 | 2 | **2 (limit 2)** |
| Seconds per message, middle | 5.8 | 7.2 | 7.0 |

The slowest message in run 2 took 16 seconds. The first load after starting takes about 2 minutes.

## Run 3: brackets against blurring

The user suggested labels such as `[place]` and `[age]` instead of rewriting. Both ways ran on the same 15 fresh messages, 12 of which name a place.

| | Blurring | Brackets |
|---|---|---|
| Meaning kept, marked by hand | 12 of 15 | **15 of 15** |
| Clue left | 2 | **1** |
| City still guessed (9 of 12 before) | 2 of 12 | **1 of 12** |
| Seconds per message, with the guesser check | 7.0 | **3.8** |

**Brackets win, so the app will use them. The 9B model is not needed for now.**

The one miss was a Hindi word ending: the message said "लाल किले" and the AI wrote "लाल किला". A close-match check fixed it. After the fixes, that message and the 15 messages from run 2 had no clue left. That is not fair proof, because the fixes were made after seeing those messages.

**Still wrong with brackets:** a B.Ed. course was labelled [place], and "20 years of selling tea" was labelled [age].

## Verdict after run 2 (blurring only)
**The idea works. The 4B model is borderline.** It reached every target on the new messages, but two of them only just. On the original 30 it missed the meaning target by one, both times.

## By language (run 2, all 45 messages)

| | City found | Meaning kept |
|---|---|---|
| English | 9 of 12 | 14 of 15 |
| Hinglish | 9 of 14 | 13 of 17 |
| Hindi | 5 of 10 | 11 of 13 |

## What we learned
1. **Guessing is good enough to build on.** Jobs and ages are mostly right.
2. **Some places are missed.** It did not link the Taj Mahal message to Agra, and put Shimla's Jakhoo temple in Delhi. The clue library (RAG) is meant to fix this.
3. **Code checks help.** Asking again when a clue is still there cut leftovers from 7 to 2 on the same 30 messages.
4. **Rewriting in Hinglish is the weakest part.** Some sentences came out broken or with invented words.

## Fix in the real app
- Catch ages written as words, and leftover blanks such as `[jagah]`.
- If a message still has a clue after the retries, tell the person instead of calling it safe.
- Prefer removing a phrase over replacing it, because replacements caused most of the odd sentences.

## Not tested yet
- Speed on the free Hugging Face hosting.
- A different, bigger model as the test guesser. Here the same model hid and guessed.
- The 9B model. Brackets made it unnecessary for now.
- Hiding people's names. The test messages had no real-looking names.

## Files
- `messages.json`, `messages_new.json`: test messages with the right answers
- `RULES.md`: marking rules, written before each run
- `run_test.py`, `run_test2.py`, `score.py`: the test programs
- `results.jsonl`, `results2_old.jsonl`, `results2_new.jsonl`: every answer
- `brackets.py`, `bracket_loop.py`, `compare.py`, `messages_fresh.json`: the bracket version and its test
- `results3_fresh.jsonl`, `results4_*.jsonl`: every answer from run 3 and after the fixes
- `marks_run1.json`, `marks_run2.json`, `marks_run3.json`: marks given by hand
