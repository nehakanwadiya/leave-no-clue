/** A pretend ChatGPT page for tests. ?box=rich uses the same kind of box as ChatGPT, ?box=plain is the simple one. */
import { baseKeymap, chainCommands, exitCode } from 'prosemirror-commands';
import { keymap } from 'prosemirror-keymap';
import { schema } from 'prosemirror-schema-basic';
import { EditorState } from 'prosemirror-state';
import { EditorView } from 'prosemirror-view';

const options = new URLSearchParams(location.search);
const form = document.querySelector('form')!;
const chat = document.querySelector('main')!;
const button = form.querySelector('button')!;
let text = () => '', clear = () => {};

function message(role: string, words = '') {
  const e = document.createElement('div');
  e.dataset.messageAuthorRole = role;
  e.textContent = words;
  chat.append(e);
  return e;
}

/** Writes the reply in small pieces, so labels get cut in the middle, like a real reply that is still coming. */
async function answer(question: string) {
  const labels = question.match(/\[[^\]]+\]/g) ?? [];
  const reply = message('assistant');
  const words = `Sure! I used ${labels.join(' and ') || 'nothing private'}. Done.`;
  for (let i = 0; i < words.length; i += 7) {
    const piece = document.createElement('span');
    piece.textContent = words.slice(i, i + 7);
    reply.append(piece);
    await new Promise((r) => setTimeout(r, 5));
  }
  reply.dataset.done = 'yes';
}

function send() {
  const words = text().trim();
  if (!words) return;
  clear();
  message('user', words);
  void fetch('/backend-api/conversation', { method: 'POST', body: JSON.stringify({ words }) });
  void answer(words);
}

if (options.get('box') === 'plain') {
  const box = document.createElement('textarea');
  box.name = 'prompt';
  form.prepend(box);
  button.type = 'submit';
  text = () => box.value;
  clear = () => (box.value = '');
  box.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    send();
  });
} else {
  const place = document.createElement('div');
  form.prepend(place);
  button.type = 'button';
  button.dataset.testid = 'send-button';
  const newLine = chainCommands(exitCode, (state, dispatch) => {
    dispatch?.(state.tr.replaceSelectionWith(schema.nodes.hard_break.create()));
    return true;
  });
  const start = () => EditorState.create({ schema, plugins: [keymap({ Enter: () => (send(), true), 'Shift-Enter': newLine }), keymap(baseKeymap)] });
  const view: EditorView = new EditorView(place, {
    state: start(),
    attributes: { id: 'prompt-textarea' },
    dispatchTransaction(change) {
      // ?stubborn=1 is a page that throws away every change except real typing and pasting.
      if (options.has('stubborn') && change.docChanged && !change.getMeta('paste') && text().length > 20) return view.updateState(view.state);
      view.updateState(view.state.apply(change));
      button.disabled = !text().trim();
    },
  });
  text = () => view.state.doc.textBetween(0, view.state.doc.content.size, '\n', '\n');
  clear = () => view.updateState(start());
  button.disabled = true;
  button.addEventListener('click', send);
}
Object.assign(window, { oldChat: () => (message('user', 'an old question'), message('assistant', 'You live in [place].')) });
