# Leave No Clue: the browser extension

It hides your private details at the moment you send a message to ChatGPT. You type as usual and press Send. ChatGPT gets
`[name]` and `[place]`, and you still see your real words in the reply.

![Four details were hidden before the message was sent](docs/card.png)

## Install it (2 minutes)

It works in Chrome, Edge and Brave on a computer.

1. Download the zip from the **Releases** page of this project and unzip it. Keep the folder, because the browser reads the extension from it.
2. Open `chrome://extensions` in the address bar.
3. Turn on **Developer mode** (top right).
4. Click **Load unpacked** and choose the folder you unzipped.
5. Open ChatGPT. If it was already open, reload the page.

Click the extension's icon to turn it off or on.

## What it hides

| Hidden | Left alone |
|---|---|
| Your name, and names of family, friends and colleagues | Your question |
| Phone numbers, emails, UPI IDs, Aadhaar, PAN, bank and card numbers, OTPs | Prices, order numbers, amounts |
| Where you live, work or study | Places you ask about, such as "best places to visit in Jaipur" |
| Your age or birth year, and your company | "10 years of experience" |

If it hides a word you need, press **Don't hide** on the card. The word stays from the next message on.

## How well it works

On 30 new made-up messages in English, Hindi and Hinglish, tried once before any fixing: 14 of the 18 private messages were
completely clean, and all 12 messages with nothing private were left alone. The four misses were then fixed, so the tests now
pass on all 30. On 103 older messages that were used to build the rules, 95 are completely clean and none lost a useful word.

**So it is a safety net, not a promise.** This version uses plain rules and a list of about 9,000 places, and no AI. It can miss:

- names written in Hindi letters or without a capital letter, such as "main sonu hoon"
- small areas and landmarks it does not know
- hints such as "the only woman driver at the depot"
- photos, files, voice messages, and very long text that ChatGPT turns into a file

## Your privacy

- Everything happens inside your browser. The extension sends nothing anywhere, and the tests check that.
- It can only work on `chatgpt.com`. Its one permission is to save its settings.
- The real words behind the labels are kept in memory until you close or reload the page. After that, old replies show labels.
- Words you choose with **Don't hide** are saved in your browser until you press **Hide again**.
- If the details can't be hidden, the message is stopped and you decide what to do.
- Your real words in a reply are part of the page on your screen. ChatGPT's own copy button gives you the labels.

## For developers

```
npm ci
npm test                      # the hiding rules
npx playwright install chromium
npm run test:browser          # the real extension in a real browser, on a pretend chat page
npm run measure               # how many test messages are completely clean
npm run build                 # makes .output/chrome-mv3, which you can load in the browser
```

| File | Job |
|---|---|
| `src/hide.ts`, `src/places.ts` | Find private words and swap them for labels |
| `src/guard.ts` | Checks every message when it is sent |
| `src/site.ts` | Everything that depends on how ChatGPT's page is built |
| `src/replies.ts` | Puts the real words back on your screen |

Places come from [GeoNames](https://www.geonames.org) (CC BY 4.0). See `public/licenses.txt`.
