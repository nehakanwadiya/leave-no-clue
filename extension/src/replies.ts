/** Puts the real words back into ChatGPT's replies, only on this screen. ChatGPT still has only the labels. */
import type { Memory } from './hide';
import { messageOf, questionBefore, replies } from './site';

const squash = (s: string) => s.replace(/\s+/g, '');

export class Replies {
  private asked = new Set<string>(); // questions sent since the page was opened

  constructor(private memory: Memory) {}

  sent(safe: string) {
    if (safe.trim()) this.asked.add(squash(safe));
  }

  watch() {
    const look = (changes: MutationRecord[]) => {
      if (!this.memory.size) return;
      const changed = new Set<HTMLElement>();
      for (const c of changes) {
        const reply = messageOf(c.target);
        if (reply) changed.add(reply);
        else if (c.addedNodes.length) replies().forEach((r) => changed.add(r));
      }
      changed.forEach((r) => this.restore(r));
    };
    new MutationObserver(look).observe(document, { childList: true, characterData: true, subtree: true });
  }

  /** Only replies to questions we checked. In an old chat, "[place]" may have meant something else. */
  private restore(reply: HTMLElement) {
    if (!reply.textContent?.includes('[') || !this.asked.has(squash(questionBefore(reply)))) return;
    const walker = document.createTreeWalker(reply, NodeFilter.SHOW_TEXT);
    const nodes: Text[] = [];
    for (let n = walker.nextNode(); n; n = walker.nextNode()) nodes.push(n as Text);
    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i]!;
      // ChatGPT may write a label in pieces, "[phone" and " no]", while the reply is still coming.
      let text = node.data, end = i;
      while (/\[[^\]]{0,20}$/.test(text) && end + 1 < nodes.length && end < i + 4) text += nodes[++end]!.data;
      const real = this.memory.restore(text);
      if (real === text) continue;
      node.data = real;
      for (let j = i + 1; j <= end; j++) nodes[j]!.data = '';
      i = end;
    }
  }
}
