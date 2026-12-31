"""The Leave No Clue website. On a laptop: python app.py, then open http://127.0.0.1:7860. Hugging Face runs the same file."""
import sys

import gradio as gr

from noclue import NAME, look
from noclue.model import HOSTED
from noclue.protect import MAX_LETTERS, numbers_only

if HOSTED:
    from noclue.hosted import protect
else:
    from noclue.protect import protect

EXAMPLES = {
    "Beauty parlour owner": "Mera naam Kavita hai, 34 saal ki hoon, Udaipur me beauty parlour chala rahi hoon. Advance ke liye UPI kavita@fakebank hai. Customer ko polite message likh do.",
    "Doctor in a small town": "I am the only lady doctor in Khargone and I just turned 45. How do I manage 80 patients a day?",
    "रिक्शा चालक": "मैं लाल किले के पास रिक्शा चलाता हूँ, मेरा नंबर 9000000033 है। गर्मी में लू से कैसे बचूँ?",
    "Nothing private": "What is the difference between a debit card and a credit card?",
}
WHERE = "It runs on Hugging Face's servers, so your message leaves your device." if HOSTED else "It runs only on this laptop."
LIMITS = f"""<div class="nc small" id="limits"><p class="small">This is a test version, so please use made-up details. {WHERE} This app does not save messages.
No tool can promise to hide everything, so read the result before you use it.</p></div>"""


def safely(text):
    """If the shared graphics card is busy or used up, still hide the numbers and say so."""
    yield numbers_only(text, "numbers")
    try:
        yield from protect(text)
    except Exception as e:  # many different errors can come from the shared graphics card
        print("AI step failed:", type(e).__name__, file=sys.stderr)  # never log the message itself
        yield numbers_only(text, "busy")


def run(text):
    """Yield the top card, the copy button, the card that explains why, and the "put my details back" part."""
    text = (text or "").strip()
    if not text:
        raise gr.Error("Please write or paste a message first.", print_exception=False)
    if len(text) > MAX_LETTERS:
        raise gr.Error(f"Please keep the message under {MAX_LETTERS} letters. Yours has {len(text)}.", print_exception=False)
    for r in safely(text):
        # Show the message only when it is finished, so nobody copies a half-safe one.
        finished = r.stage not in look.AT
        if finished:
            yield look.safe_card(r), gr.update(visible=True, value="Copy safe message"), look.why_card(r, text), gr.update(visible=bool(r.key))
        else:
            yield look.progress(r), gr.update(visible=False), "", gr.update(visible=False)


def clear():
    return look.START, gr.update(visible=False), "", gr.update(visible=False), "", ""


def html_box(value, **more):
    return gr.HTML(value, apply_default_css=False, padding=False, **more)


with gr.Blocks(title=f"{NAME}: ask AI without telling it who you are", analytics_enabled=False) as page:
    html_box(look.HEADER)
    with gr.Row(equal_height=False):
        with gr.Column(min_width=320):
            box = gr.Textbox(label="Your message", placeholder="Paste what you want to ask", lines=7, max_lines=14, autofocus=True)
            go = gr.Button("Hide my details", variant="primary", size="lg")
            gr.Examples([[v] for v in EXAMPLES.values()], box, label="Try an example", example_labels=list(EXAMPLES))
        with gr.Column(min_width=320):
            out = html_box(look.START)
            copy = gr.Button("Copy safe message", variant="primary", size="lg", visible=False)
            why = html_box("")
            with gr.Accordion("Got the chatbot's reply? Put your details back", open=False, visible=False) as back:
                reply = gr.Textbox(label="The chatbot's reply", placeholder="Paste the reply that has [place] or [name] in it", lines=4, max_lines=12)
                put = gr.Button("Put my details back")
                real = gr.Textbox(label="Reply with your details (made in your browser, not sent to us)", lines=4, max_lines=12, interactive=False, buttons=["copy"])
    html_box(LIMITS)

    # A new message clears the old result, so nobody copies the wrong one.
    box.change(clear, None, [out, copy, why, back, reply, real], api_visibility="private", queue=False, show_progress="hidden")
    gr.on([go.click, box.submit], run, box, [out, copy, why, back], api_visibility="private", concurrency_limit=4 if HOSTED else 1, show_progress="hidden")
    copy.click(None, None, copy, js=look.COPY)
    put.click(None, reply, real, js=look.RESTORE)

if __name__ == "__main__":
    where = {} if HOSTED else {"server_name": "127.0.0.1", "server_port": 7860}  # Hugging Face sets its own address
    page.launch(**where, share=False, ssr_mode=False, css=look.CSS, theme=look.THEME, footer_links=["gradio"])
