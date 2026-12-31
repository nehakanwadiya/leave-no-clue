/** Reads and changes the message box. ChatGPT has two kinds: a plain box, and a rich one that keeps its own copy of the text. */
interface Part {
  node: Text;
  start: number;
}

const BLOCK = new Set(['P', 'DIV', 'LI', 'PRE', 'BLOCKQUOTE', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'UL', 'OL']);
const isPlain = (box: HTMLElement): box is HTMLTextAreaElement => box instanceof HTMLTextAreaElement;

function parts(box: HTMLElement) {
  const list: Part[] = [];
  let text = '', newLine = false;
  const walk = (node: Node) => {
    if (node instanceof Text) {
      if (!node.data) return;
      if (newLine && text) text += '\n';
      newLine = false;
      list.push({ node, start: text.length });
      text += node.data;
    } else if (node instanceof Element) {
      if (node.tagName === 'BR' && !node.classList.contains('ProseMirror-trailingBreak')) text += '\n';
      const block = BLOCK.has(node.tagName) && node !== box;
      if (block) newLine = true;
      node.childNodes.forEach(walk);
      if (block) newLine = true;
    }
  };
  walk(box);
  return { list, text };
}

/** The text in the box. Special spaces become normal ones, so the length stays the same. */
export function read(box: HTMLElement) {
  return (isPlain(box) ? box.value : parts(box).text).replace(/\u00a0/g, ' ');
}

const pause = (ms = 0) => new Promise<void>((r) => setTimeout(r, ms));

/** Swaps one part of the text the same way typing would, so ChatGPT's own copy of the text changes too. */
export async function replace(box: HTMLElement, start: number, end: number, words: string) {
  box.focus();
  if (isPlain(box)) {
    box.setSelectionRange(start, end);
  } else {
    const { list } = parts(box);
    const first = list.findLast((p) => p.start <= start), last = list.find((p) => p.start + p.node.length >= end);
    if (!first || !last) return;
    getSelection()?.setBaseAndExtent(first.node, start - first.start, last.node, end - last.start);
    await pause();
  }
  document.execCommand('insertText', false, words);
  await pause();
}

export async function waitFor<T>(get: () => T | null, ms: number): Promise<T | null> {
  for (const until = Date.now() + ms; ; await pause(20)) {
    const value = get();
    if (value || Date.now() > until) return value;
  }
}
