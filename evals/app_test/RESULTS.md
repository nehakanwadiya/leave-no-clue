# Step 2 results

Run on 31 December 2026 on the laptop, with Qwen3.5-4B. Every message is made up. The targets were written before each run, in `RULES.md`.

| Messages | Nothing private left | Nothing needed hidden | City or age known, before and after | Middle time |
|---|---|---|---|---|
| Set A, 20 new | **20 of 20** (target 18) | 17 of 20 (target 18, **missed by one**) | 14, then 1 | 6.0 s |
| Set B, 15 new, after fixing A | **13 of 15** (target 13) | **15 of 15** (target 13) | 11, then 1 | 5.9 s |
| Set C, 8 new, after fixing B | **8 of 8** | **8 of 8** | 5, then 0 | 5.4 s |

Set C is small and had no target written beforehand, so it is only a quick check.

## What went wrong, and the fix
| Mistake | Fix |
|---|---|
| Hindi work words marked as places: "मोची", "चिकनकारी" | A Hindi word from the guesser must be followed by a word such as "में" or "के पास" |
| A father's age hidden, though the chatbot needs it | Ages of other people stay, unless they help the guesser |
| Names missed in "Main Imran," and "I am Joseph," | A plain-code rule for how people introduce themselves |
| "20 saal ho gaye" counted as an age | Lengths of time are recognised |
| "B.Ed" marked as a place | Courses and exams are on a list of ordinary words |

All ten messages that went wrong, or were close to it, were run again and came out right. That shows the fixes work, but it is not fair proof, because the fixes were made after seeing them.

## Known limits
- The guesser is a small model. It does not know places such as Hawa Mahal well, so "before" can say "Can't tell" when a bigger AI would know. The clue library should help.
- The same model hides and guesses. A different test guesser comes later.
- Work is shown but not hidden. A rare job can still point to someone.
- It asks for made-up details only. Real private messages have not been tested.
