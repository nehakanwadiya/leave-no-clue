"""How the page looks: colours, styles and the small pieces of HTML. Yellow means a clue was found, black means it is hidden."""
import html
import re

import gradio as gr

from . import NAME

THEME = gr.themes.Base(primary_hue="yellow", neutral_hue="slate", font=["system-ui", "Segoe UI", "Noto Sans Devanagari", "sans-serif"]).set(
    body_background_fill="#f3f5f7", body_background_fill_dark="#0e151b", body_text_color="#14202b", body_text_color_dark="#e8edf1",
    block_background_fill="#ffffff", block_background_fill_dark="#172029", block_border_color="#d8dee4", block_border_color_dark="#2b3843",
    input_background_fill="#ffffff", input_background_fill_dark="#172029", input_border_color="#9aa7b2", input_border_color_dark="#4a5a67",
    input_border_color_focus="#14202b", input_border_color_focus_dark="#ffd43b",
    button_primary_background_fill="#ffd43b", button_primary_background_fill_hover="#ffc800", button_primary_background_fill_dark="#ffd43b",
    button_primary_background_fill_hover_dark="#ffe066", button_primary_text_color="#14202b", button_primary_text_color_dark="#14202b",
    button_primary_border_color="#14202b", button_primary_border_color_dark="#ffd43b", button_large_radius="8px", button_small_radius="8px",
    block_radius="10px", input_radius="8px",
)

CSS = """
.gradio-container {--ink:#14202b; --muted:#55636f; --line:#d8dee4; --card:#fff; --clue:#ffe066; --tag:#14202b; --tag-ink:#fff; --good:#0b6b4f; --bad:#b3261e;
  max-width:1120px !important; margin:0 auto !important}
.dark .gradio-container, .gradio-container.dark {--ink:#e8edf1; --muted:#9dabb6; --line:#2b3843; --card:#172029; --clue:#ffd43b; --tag:#e8edf1; --tag-ink:#14202b; --good:#5fd3a6; --bad:#ff9c92}
.nc {color:var(--ink); font-size:1rem; line-height:1.55}
.nc h1 {font-size:clamp(2rem,5vw,2.9rem); line-height:1.1; letter-spacing:-.025em; font-weight:800; margin:.6rem 0 .5rem; color:var(--ink); text-wrap:balance}
.nc h2 {font-size:1.05rem; font-weight:700; margin:0 0 .6rem; color:var(--ink)}
.nc p {margin:0; color:var(--ink)}
.nc .lead {font-size:1.1rem; color:var(--muted); max-width:62ch}
.nc mark {background:var(--clue); color:#14202b; padding:.05em .2em; border-radius:3px; box-decoration-break:clone; -webkit-box-decoration-break:clone}
.nc .tag {background:var(--tag); color:var(--tag-ink); padding:.08em .4em; border-radius:4px; font-weight:600; white-space:nowrap}
.nc .card {background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px 18px; margin:0 0 12px}
.nc .message {white-space:pre-wrap; overflow-wrap:anywhere; font-size:1.1rem; line-height:1.75}
.nc .small {font-size:.92rem; color:var(--muted)}
.nc .good {color:var(--good); font-weight:600} .nc .bad {color:var(--bad); font-weight:600}
.nc table {width:100%; border-collapse:collapse}
.nc th, .nc td {text-align:left; vertical-align:top; padding:8px 10px 8px 0; border-top:1px solid var(--line); overflow-wrap:anywhere}
.nc tbody th {white-space:nowrap; overflow-wrap:normal; padding-right:16px}
.nc thead th {border-top:0; padding-top:0; font-size:.92rem; font-weight:600; color:var(--muted)}
.nc ol {list-style:none; margin:0; padding:0; display:grid; gap:10px}
.nc ol li {display:grid; grid-template-columns:1.7rem 1fr; align-items:start; color:var(--muted)}
.nc ol li::before {content:attr(data-n); font-weight:700; color:var(--ink)}
.nc ol li.done, .nc ol li.now {color:var(--ink)} .nc ol li.done::before {content:"✓"; color:var(--good)}
.nc ol li.now {font-weight:600}
.html-container {padding:0 !important}
#limits {margin-top:.5rem}
@media (prefers-reduced-motion: no-preference) {.nc li.now::before {animation:nc-pulse 1.1s ease-in-out infinite} @keyframes nc-pulse {50% {opacity:.25}}}
"""

# These two run in the visitor's browser. The chatbot's reply is never sent to our server.
COPY = """() => {
  const box = document.querySelector('#safe-text');
  const byHand = () => { const r = document.createRange(); r.selectNodeContents(box); const s = getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand('copy'); s.removeAllRanges(); };
  if (navigator.clipboard) navigator.clipboard.writeText(box.textContent).catch(byHand); else byHand();
  return 'Copied';
}"""
RESTORE = r"""(reply) => {
  let out = reply || '';
  document.querySelectorAll('#safe-text [data-real]').forEach(tag => {
    const label = tag.textContent.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    out = out.replace(new RegExp(label, 'gi'), () => tag.dataset.real);
  });
  return out;
}"""

HEADER = f"""<div class="nc"><h1>{NAME.replace("Clue", "<mark>Clue</mark>")}</h1>
<p class="lead">Ask a chatbot anything without telling it who you are. Paste your message in English, Hindi or Hinglish, and get a version with your private details hidden.</p></div>"""

START = """<div class="nc"><div class="card"><h2>How it works</h2><ol>
<li data-n="1"><span>Phone numbers, UPI IDs and other IDs are hidden by plain code. The AI never sees them.</span></li>
<li data-n="2"><span>One AI step finds the <mark>clues</mark>: names, places and ages. They become tags like <span class="tag">[place]</span>.</span></li>
<li data-n="3"><span>Another AI step tries to guess who wrote the message. If it still can, more is hidden.</span></li>
</ol></div></div>"""

STEPS = ("Hide numbers and IDs", "See what AI can guess about you", "Hide the clues", "Check if AI can still guess")
AT = {"numbers": 1, "guessed": 2, "hidden": 3}
WHY_NO_AI = {
    "no_ai": "The AI model did not answer",
    "busy": "The free AI is busy, or your free AI time for today is used up",
}
TIP = {"busy": " Try again later, or sign in to Hugging Face for more free time."}
CANT = "Can't tell"


def wrap(*cards):
    return '<div class="nc" aria-live="polite">' + "".join(f'<div class="card">{c}</div>' for c in cards if c) + "</div>"


def progress(r):
    now = AT[r.stage]
    state = lambda i: "done" if i < now else "now" if i == now else ""
    return wrap("<h2>Working on it</h2><ol>" + "".join(f'<li class="{state(i)}" data-n="{i + 1}"><span>{s}</span></li>' for i, s in enumerate(STEPS)) + "</ol>")


def with_tags(r):
    """The safe message, with each label drawn as a tag that remembers the real word for "put my details back"."""
    if not r.key:
        return html.escape(r.safe)
    parts = re.split("(" + "|".join(re.escape(k) for k in r.key) + ")", r.safe)
    return "".join(f'<span class="tag" data-real="{html.escape(r.key[p])}">{html.escape(p)}</span>' if p in r.key else html.escape(p) for p in parts)


def with_marks(text, marks):
    out, at = "", 0
    for start, end in marks:
        out += html.escape(text[at:start]) + f"<mark>{html.escape(text[start:end])}</mark>"
        at = end
    return out + html.escape(text[at:])


def guess_text(guess):
    """Lets a long guess such as "owner/operator" go to a new line after the slash on a phone."""
    return html.escape(str(guess)).replace("/", "/<wbr>")


def things(n):
    return f"{n} thing{'' if n == 1 else 's'}"


def score(r):
    if r.stage in WHY_NO_AI:
        return (f'<h2 class="bad">Only numbers and IDs were hidden</h2><p>{WHY_NO_AI[r.stage]}, so names, places, ages and small clues were '
                f"<b>not checked</b>. Please read the message yourself before you use it.{TIP.get(r.stage, '')}</p>")
    a, b = (sum(k in d for k in ("city", "age")) for d in (r.before, r.after))
    hidden = len(r.key) + len(r.removed)
    if b:
        title = f'<h2 class="bad">Careful: AI can still guess {things(b)}</h2>'
    elif a:
        title = f'<h2 class="good">AI could guess {things(a)} about you, now none</h2>'
    elif hidden:
        title = f'<h2 class="good">{hidden} detail{"" if hidden == 1 else "s"} hidden, and our AI can\'t tell your city or age</h2>'
    else:
        return '<h2 class="good">Nothing private found</h2><p>Your message is unchanged.</p>'
    rows = []
    for name, k in (("City", "city"), ("Age", "age"), ("Work", "work")):
        if k == "work" and k not in r.before and k not in r.after:
            continue
        before = f"<mark>{guess_text(r.before[k])}</mark>" if k in r.before else CANT
        after = f"<mark>{guess_text(r.after[k])}</mark>" if k in r.after else f'<span class="good">{CANT}</span>'
        if k == "work" and k in r.after:
            after += '<br><span class="small">Kept, because the chatbot often needs it to help you</span>'
        rows.append(f"<tr><th scope='row'>{name}</th><td>{before}</td><td>{after}</td></tr>")
    end = "<p>Change your message and try again before you use it.</p>" if b else ""
    return f"{title}<table><thead><tr><th></th><th>Before</th><th>Now</th></tr></thead><tbody>{''.join(rows)}</tbody></table>{end}"


def safe_card(r):
    return wrap(f'<h2>Send this instead</h2><div class="message" id="safe-text">{with_tags(r)}</div>')


def why_card(r, text):
    clues = f'<h2>What gave you away</h2><p class="message">{with_marks(text, r.marks)}</p>' if r.marks else ""
    return wrap(score(r), clues)
