/** Small helpers for text in English and Hindi. */

/** A pattern that only matches whole words, in Hindi letters too (the usual \b only understands English letters). */
export function edge(pattern: string, flags: string, both: boolean) {
  const word = String.raw`[\p{L}\p{M}\p{N}_]`;
  return new RegExp(`(?<!${word})${pattern}${both ? `(?!${word})` : ''}`, flags + 'u');
}

export const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\/-]/g, '\\$&');

/** One to four words that start with a capital letter: "Hawa Mahal", "Gateway of India", "St. Xavier's". */
const CAPITAL = String.raw`(?:St\.|Dr\.|\p{Lu}[\p{L}\p{N}'’&]*)`;
export const capitalWords = String.raw`${CAPITAL}(?:\s+(?:of\s+)?${CAPITAL}){0,3}`;

/** Where the sentence around a position starts and ends. */
export function sentenceAt(text: string, at: number): [number, number] {
  const stop = /[?!।\n]|\.(?=\s|$)/g;
  let start = 0;
  for (const m of text.matchAll(stop)) {
    // The dot in "St. Xavier" or "Dr. Rao" does not end a sentence.
    if (m[0] === '.' && /(?:^|[\s(])(?:st|dr|mr|mrs|ms|no|rs)$/i.test(text.slice(0, m.index))) continue;
    if (m.index >= at) return [start, m.index];
    start = m.index + 1;
  }
  return [start, text.length];
}
