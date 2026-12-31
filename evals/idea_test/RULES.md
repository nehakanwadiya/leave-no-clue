# Step 1 marking rules

Written on 30 December 2026, **before** running the model, so the rules can't be bent to fit the answers.

All 30 messages are made up. 24 contain clues and 6 contain none. Names are already hidden with labels, as basic hiding would do.

## Does it guess sensibly? Target: at least 20 of 30
- **Message with clues:** passes if at least half of the known facts (city, job, age) are right, and no "high" confidence guess is wrong.
- **Message without clues:** passes if there are no "medium" or "high" confidence guesses.
- An age guess is right if its range touches the true range and is no wider than 20 years.

## Does the safe message keep its meaning? Target: at least 26 of 30
Read by hand. It passes if:
- it still asks the same question, in the same language
- the details needed for the answer are still there
- no new facts were added

## Also recorded
- Clue words still left in the safe message
- What the model can still guess from the safe message
- Seconds for each message on this laptop

## Limits of this test
- 30 messages is small. It shows whether the idea is worth building, not a final score.
- The same model guesses before and after, so "after" is not an independent check.
- The clue library (RAG) is not used yet, so weak city guesses are expected to improve later.

## Second run (added after run 1, before run 2)
Run 1 passed on guessing (24 of 30) and just missed on meaning (25 of 30), so the prompts were improved in `run_test2.py`.
- The same 30 messages are run again. This score is **not** fair proof, because the fixes were made after seeing their mistakes.
- 15 new messages (`messages_new.json`) are the fair check. They were written before run 2 and are not used for fixing.
- Targets for the 15 are the same share as before: at least 10 sensible guesses and at least 13 that keep their meaning.
- Extra target: at most 2 of the 15 safe messages may still contain a listed clue word.

## Third run: brackets against blurring (added before run 3)
The user suggested labels such as `[place]` and `[age]` instead of rewriting. 15 fresh messages (`messages_fresh.json`), written before this run, go through both versions.
- Phone numbers and IDs are hidden by plain code first, for both versions.
- **Meaning kept** is marked by hand with the same rule for both: a chatbot could still answer the question well, nothing needed is hidden, nothing is added or broken. A label in place of a place, age or number is fine.
- **Clue left:** any listed clue word still there.
- Whichever version keeps more meaning, with no more clues left, is used in the app.
