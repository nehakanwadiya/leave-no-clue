import { describe, expect, it, test } from 'vitest';
import { find, Memory } from '../../src/hide';
import fresh from './new-messages.json';
import old from './old-messages.json';

const hide = (text: string, keep: string[] = []) => new Memory().hide(text, find(text, new Set(keep)));

test.each([
  ['Call 90000 00011', 'Call [phone no]'],
  ['UPI rajmithai@fakebank hai', 'UPI [upi id] hai'],
  ['Aadhaar 1234 5678 9012', 'Aadhaar [aadhaar]'],
  ['OTP 482913 aaya', 'OTP [otp] aaya'],
  ['password: abc123x', 'password: [password]'],
  ['order 4821, Rs 5000, 36 hours', 'order 4821, Rs 5000, 36 hours'],
])('numbers: %s', (text, safe) => expect(hide(text)).toBe(safe));

test.each([
  ['I live in Jaipur and I sell sarees.', 'I live in [place] and I sell sarees.'],
  ['We live in Jaipur. Suggest simple recipes', 'We live in [place]. Suggest simple recipes'],
  ['What are the best places to visit in Jaipur?', 'What are the best places to visit in Jaipur?'],
  ['I want a trip to Goa', 'I want a trip to Goa'],
  ['Mera ghar Kothrud, Pune me hai', 'Mera ghar [place] me hai'],
  ['Main Taj Mahal ke paas rehta hoon', 'Main [place] ke paas rehta hoon'],
  ['मैं लखनऊ में रहती हूँ', 'मैं [place] में रहती हूँ'],
  ['मैं 15 साल से मोची हूँ', 'मैं 15 साल से मोची हूँ'],
])('places: %s', (text, safe) => expect(hide(text)).toBe(safe));

test.each([
  ['main 20 saal ka hoon', 'main [age] saal ka hoon'],
  ['I just turned 40', 'I just turned [age]'],
  ['मेरी उम्र 52 साल है', 'मेरी उम्र [age] साल है'],
  ['main 10 saal se vakil hoon', 'main 10 saal se vakil hoon'],
  ['a plumber for 12 years', 'a plumber for 12 years'],
  ['Mere pita 72 saal ke hain', 'Mere pita 72 saal ke hain'],
  ['Papa ki shop hai, main 19 ka hoon', 'Papa ki shop hai, main [age] ka hoon'],
  ['I am 5 minutes away', 'I am 5 minutes away'],
])('ages: %s', (text, safe) => expect(hide(text)).toBe(safe));

test.each([
  ['I am Joseph, a fisherman', 'I am [name], a fisherman'],
  ['I am Indian.', 'I am Indian.'],
  ['Main Student hoon', 'Main Student hoon'],
  ['My friend Suresh is late', 'My friend [name] is late'],
  ['I work at Infosys', 'I work at [company]'],
])('names and companies: %s', (text, safe) => expect(hide(text)).toBe(safe));

describe('all test messages', () => {
  it('finds every detail that the plain code of the website finds', () => {
    for (const m of old) {
      const found = find(m.text);
      for (const [value, label] of m.python as [string, string][]) {
        expect(found.some((f) => f.value.includes(value) && f.label === label), `${m.id}: ${value}`).toBe(true);
      }
    }
  });
  it('does not get worse', () => {
    const clean = (text: string, words: string[]) => !words.some((w) => hide(text).toLowerCase().includes(w.toLowerCase()));
    expect(old.filter((m) => clean(m.text, m.must_go ?? [])).length).toBeGreaterThanOrEqual(95);
    expect(fresh.filter((m) => clean(m.text, m.go)).length).toBe(30);
    for (const m of [...old.map((o) => ({ text: o.text, stay: o.must_stay ?? [] })), ...fresh]) {
      for (const word of m.stay) expect(hide(m.text).toLowerCase()).toContain(word.toLowerCase());
    }
  });
  it('finds nothing more in a safe message, and can put every word back', () => {
    for (const m of [...old, ...fresh]) {
      const memory = new Memory();
      let safe = m.text;
      for (let i = 0; i < 2; i++) safe = memory.hide(safe, find(safe));
      expect(find(safe), safe).toEqual([]);
      expect(memory.restore(safe).toLowerCase()).toBe(m.text.toLowerCase());
    }
  });
});

test('the same word keeps its label, and a new word gets a new number', () => {
  const memory = new Memory();
  const say = (text: string) => memory.hide(text, find(text));
  expect(say('I live in Pune')).toBe('I live in [place]');
  expect(say('I live in Surat now, not in pune')).toBe('I live in [place 2] now, not in [place]');
  expect(memory.restore('From [Place] to [place_2], see [1] and [x]')).toBe('From Pune to Surat, see [1] and [x]');
});

test('words the person chose to keep are not hidden', () => {
  expect(hide('I live in Pune, call 90000 00011', ['pune'])).toBe('I live in Pune, call [phone no]');
});

test('a very long message is checked quickly', () => {
  const text = 'I live in Pune and my number is 90000 00011. Kal exam hai, kya karu? '.repeat(300);
  const start = performance.now();
  expect(find(text).length).toBe(600);
  expect(performance.now() - start).toBeLessThan(2000);
});
