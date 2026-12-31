/** Two settings, saved in this browser only: is it on, and which words the person chose not to hide. */
import { browser } from 'wxt/browser';

export interface Settings {
  on: boolean;
  keep: string[];
}

const START: Settings = { on: true, keep: [] };

export async function load(): Promise<Settings> {
  return { ...START, ...(await browser.storage.local.get(['on', 'keep'])) };
}

export async function save(change: Partial<Settings>) {
  await browser.storage.local.set(change);
}

export async function keepWord(word: string) {
  const { keep } = await load();
  await save({ keep: [...new Set([...keep, word.toLowerCase()])] });
}

/** Live settings for the page. Until they are loaded, hiding is on. */
export function follow() {
  const now = { on: START.on, keep: new Set<string>() };
  const update = async () => {
    const s = await load();
    now.on = s.on;
    now.keep = new Set(s.keep);
  };
  void update().catch(() => {});
  browser.storage.onChanged.addListener(() => void update().catch(() => {}));
  return now;
}
