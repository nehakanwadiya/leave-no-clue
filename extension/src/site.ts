/** How to find things on ChatGPT's page. If ChatGPT changes its page, this is the file to fix. */
const BOX = 'textarea, [contenteditable="true"]';
const SEND = '[data-testid="send-button"], button[aria-label="Send prompt"], button[aria-label="Send message"], form button[type="submit"]';

const visible = (e: Element) => e.getClientRects().length > 0;
const sends = (b: Element) => b.matches(SEND) || b.textContent?.trim() === 'Send';

/** The message box that an event happened in, if any. */
export function boxOf(target: EventTarget | null): HTMLElement | null {
  return target instanceof Element ? target.closest<HTMLElement>(BOX) : null;
}

/** The message box closest to a button. It also finds the box for changing an older message. */
function boxNear(button: Element) {
  for (let e = button.parentElement; e; e = e.parentElement) {
    const box = [...e.querySelectorAll<HTMLElement>(BOX)].find(visible);
    if (box) return box;
  }
  return null;
}

/** If this click would send a message, return the button and the box with that message. */
export function clickToSend(target: EventTarget | null) {
  const button = target instanceof Element ? target.closest('button') : null;
  const box = button && sends(button) ? boxNear(button) : null;
  return button && box ? { button, box } : null;
}

export function boxInForm(form: EventTarget | null) {
  return form instanceof Element ? ([...form.querySelectorAll<HTMLElement>(BOX)].find(visible) ?? null) : null;
}

/** The Send button closest to this box, once it can be pressed. */
export function sendButton(box: HTMLElement) {
  for (let e = box.parentElement; e; e = e.parentElement) {
    const button = [...e.querySelectorAll('button')].find((b) => visible(b) && sends(b));
    if (button) return button.disabled ? null : button;
  }
  return null;
}

const MESSAGE = '[data-message-author-role]';

export function messageOf(node: Node) {
  const e = node instanceof Element ? node : node.parentElement;
  return e?.closest<HTMLElement>('[data-message-author-role="assistant"]') ?? null;
}

export const replies = () => document.querySelectorAll<HTMLElement>('[data-message-author-role="assistant"]');

/** What the person asked just before this reply. */
export function questionBefore(reply: HTMLElement) {
  const all = [...document.querySelectorAll<HTMLElement>(MESSAGE)];
  for (let i = all.indexOf(reply) - 1; i >= 0; i--) if (all[i]!.dataset.messageAuthorRole === 'user') return all[i]!.textContent ?? '';
  return '';
}
