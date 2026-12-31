/** Checks every message at the moment it is sent. If anything goes wrong, the message is not sent. */
import { read, replace, waitFor } from './box';
import { find, type Found, type Memory } from './hide';
import type { Note } from './note';
import type { Replies } from './replies';
import { boxInForm, boxOf, clickToSend, sendButton } from './site';

const ROUNDS = 3;

export interface Tools {
  memory: Memory;
  note: Note;
  replies: Replies;
  settings: { on: boolean; keep: ReadonlySet<string> };
}

export function guard({ memory, note, replies, settings }: Tools) {
  let busy = false;
  let allowOnce: string | null = null; // the exact text the person chose to send as it is

  const stop = (e: Event) => {
    e.preventDefault();
    e.stopImmediatePropagation();
  };

  // The button the person pressed. It is only missing when they pressed Enter, or when the page has replaced it.
  const ready = (box: HTMLElement, pressed?: HTMLButtonElement) => (pressed?.isConnected && !pressed.disabled ? pressed : sendButton(box));

  function fail(box: HTMLElement, pressed?: HTMLButtonElement) {
    note.failed(() => {
      allowOnce = read(box);
      ready(box, pressed)?.click();
    });
  }

  /** Hides everything found, then makes sure the box really holds the safe text. */
  async function hideAll(box: HTMLElement, first: Found[]) {
    const hidden: Found[] = [];
    let found = first;
    for (let round = 0; found.length; round++) {
      if (round === ROUNDS) return null;
      const safe = memory.hide(read(box), found);
      for (const f of found.toReversed()) await replace(box, f.start, f.end, memory.label(f));
      if (read(box) !== safe) return null;
      hidden.push(...found);
      found = find(safe, settings.keep);
    }
    return hidden;
  }

  async function hideAndSend(box: HTMLElement, found: Found[], pressed?: HTMLButtonElement) {
    const hidden = await hideAll(box, found).catch(() => null);
    const button = hidden && (await waitFor(() => ready(box, pressed), 1000));
    busy = false;
    if (!hidden) return fail(box, pressed);
    note.hidden(hidden.map((f) => ({ label: memory.label(f), value: f.value })), !!button);
    button?.click(); // this click is checked again, like any other
  }

  function check(e: Event, box: HTMLElement, pressed?: HTMLButtonElement) {
    if (busy) return stop(e);
    if (!settings.on) return;
    try {
      const text = read(box);
      if (allowOnce !== null && allowOnce === text) return;
      allowOnce = null;
      const found = find(text, settings.keep);
      if (!found.length) return replies.sent(text);
      stop(e);
      busy = true;
      void hideAndSend(box, found, pressed);
    } catch {
      stop(e);
      busy = false;
      fail(box, pressed);
    }
  }

  // Listening on the window, before the page itself, means the page never sees the first press of Send.
  addEventListener('keydown', (e) => {
    const box = boxOf(e.target);
    if (!box) return;
    if (busy) return stop(e);
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) check(e, box);
  }, true);
  addEventListener('click', (e) => {
    const send = clickToSend(e.target);
    if (send) check(e, send.box, send.button);
  }, true);
  addEventListener('submit', (e) => {
    const box = boxInForm(e.target);
    if (box) check(e, box);
  }, true);
}
