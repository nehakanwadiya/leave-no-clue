/** The small card that says what was hidden. It is closed to the page, so ChatGPT's code can't read it. */
const CSS = `
:host {all:initial}
.card {position:fixed; right:16px; bottom:16px; z-index:2147483647; width:300px; max-width:calc(100vw - 32px); box-sizing:border-box; padding:14px 16px;
  font:14px/1.45 system-ui,'Segoe UI',sans-serif; color:#16202c; background:#fff; border:1px solid #d8dee6; border-radius:10px; box-shadow:0 8px 28px rgb(0 0 0 / .18)}
.top {display:flex; justify-content:space-between; align-items:center; gap:8px; font-weight:600}
ul {list-style:none; margin:10px 0 0; padding:0; max-height:40vh; overflow:auto}
li {display:flex; align-items:center; gap:6px; padding:4px 0}
mark {background:#ffd43b; color:#16202c; padding:1px 5px; border-radius:3px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; min-width:0}
b {background:#16202c; color:#fff; font-weight:600; padding:1px 6px; border-radius:3px; white-space:nowrap}
button {font:inherit; font-size:13px; color:inherit; background:none; border:0; padding:4px 6px; border-radius:6px; cursor:pointer; text-decoration:underline}
button:focus-visible {outline:2px solid #1864ab}
li button, li span {margin-left:auto; white-space:nowrap; font-size:13px}
.low {margin:6px 0 0 -6px}
p {margin:8px 0 0; color:#4b5563}
@media (prefers-color-scheme:dark) {
  .card {color:#e8edf3; background:#18212c; border-color:#2f3b49} b {background:#e8edf3; color:#16202c} p {color:#aab6c3}
}`;
const STAY = 9000;

function make<K extends keyof HTMLElementTagNameMap>(tag: K, text = '', className = '') {
  const e = document.createElement(tag);
  e.textContent = text; // never HTML: this text can come from a message
  if (className) e.className = className;
  return e;
}

export class Note {
  private host = document.createElement('leave-no-clue');
  private root = this.host.attachShadow({ mode: 'closed' });
  private timer = 0;

  constructor(private keep: (word: string) => void) {}

  private show(title: string, ...inside: Node[]) {
    const card = make('div', '', 'card');
    card.setAttribute('role', 'status');
    const top = make('div', '', 'top');
    const close = make('button', 'Close');
    close.onclick = () => this.host.remove();
    top.append(make('span', title), close);
    card.append(top, ...inside);
    this.root.replaceChildren(make('style', CSS), card);
    document.documentElement.append(this.host);
    clearTimeout(this.timer);
    return card;
  }

  hidden(items: { label: string; value: string }[], sent: boolean) {
    const seen = new Map(items.map((i) => [i.label, i.value]));
    const list = make('ul');
    for (const [label, value] of seen) {
      const row = make('li');
      const keep = make('button', "Don't hide");
      keep.title = 'Leave this word as it is from the next message';
      keep.onclick = () => {
        this.keep(value);
        keep.replaceWith(make('span', "Won't be hidden"));
      };
      row.append(make('mark', value), '→', make('b', label), keep);
      list.append(row);
    }
    const title = seen.size === 1 ? '1 detail hidden' : `${seen.size} details hidden`;
    const card = this.show(title, list, make('p', sent ? 'ChatGPT got these labels, not your words.' : 'Now press Send. ChatGPT will get these labels, not your words.'));
    const later = () => (this.timer = window.setTimeout(() => this.host.remove(), STAY));
    card.onpointerenter = () => clearTimeout(this.timer);
    card.onpointerleave = later;
    if (sent) later();
  }

  failed(sendAnyway: () => void) {
    const anyway = make('button', 'Send it without hiding', 'low');
    anyway.onclick = () => {
      this.host.remove();
      sendAnyway();
    };
    this.show('Not sent', make('p', 'Your details could not be hidden, so the message was stopped. Check the message box before you try again.'), anyway);
  }
}
