/**
 * Finds the private parts of a message. Plain code only: nothing here uses the internet, and nothing leaves the browser.
 * The rules for numbers and names are the same as the website's (noclue/rules.py).
 */
import { Analyzer } from 'indicmask';
import { findPlaces, isPlace } from './places';
import { capitalWords, edge, escape, sentenceAt } from './text';

export interface Found {
  start: number;
  end: number;
  label: string;
  value: string;
}

const LABELS: Record<string, string> = {
  PHONE: 'phone no', EMAIL: 'email', UPI: 'upi id', PAN: 'pan', AADHAAR: 'aadhaar', AADHAAR_VID: 'aadhaar', GSTIN: 'gst no',
  IFSC: 'bank code', BANK_ACCOUNT: 'account no', CARD: 'card no', PINCODE: 'pincode', NAME: 'name',
};

// Backups for things indicmask skips, such as an Aadhaar number typed with a mistake in it.
const BACKUP: [string, RegExp][] = [
  ['email', /(?<![\w.+-])[\w.+-]+@[\w-]+\.[\w.-]+\w/dg],
  ['upi id', /(?<![\w.-])[\w.-]{2,}@[a-zA-Z]{2,}\b/dg],
  ['aadhaar', /(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?![ -]?\d)/dg],
  ['phone no', /(?<!\d)(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)/dg],
  ['otp', /\botp\b\D{0,12}(\d{4,8})(?!\d)/dgi],
  ['password', /\bpassword\b(?:\s+(?:is|hai))?\s*[:=]?\s*((?=\S*\d)\S{4,})/dgi],
];

// "I am Joseph," or "Main Imran hoon". A capital letter is needed.
const INTRO = edge(String.raw`(?:[Ii] am|[Ii]['’]?m|[Mm]yself|[Tt]his is|[Mm]y name is|[Mm]ain?|[Hh]um)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})(?=\s*(?:[,.!।]|$|(?:hoon|hun|hu|hai|and|aur|from|here|bol)\b))`, 'dg', false);
const NOT_NAMES = new Set(`indian hindu muslim christian sikh jain buddhist hindustani gujarati marathi punjabi bengali tamil telugu bihari
engineer doctor teacher student nurse manager developer driver farmer lawyer vakil accountant designer professor software senior junior
sorry confused worried new fine ok okay happy sad sick very not also bhi yahan english hindi mother father mom dad sir madam team all everyone there friends chatgpt claude gemini
btech mtech bsc msc bcom mcom bca mca mba bba bed med mbbs bds phd iti upsc ssc neet jee cat ca ias ips`.split(/\s+/));

// "my friend Suresh", "Meri behen Pooja". A capital letter is needed.
const RELATIVE = edge(String.raw`(?:[Mm]y|[Oo]ur|[Mm]er[aie]|[Hh]amar[aie]|[Hh]umar[aie]|[Aa]pn[aie])\s+(?:\p{Ll}+\s+){0,2}?(?:father|dad|papa|pita|mother|mom|mummy|maa|son|beta|bete|daughter|beti|brother|bhai|sister|behen|bahan|wife|patni|biwi|husband|pati|dada|dadi|nana|nani|uncle|aunt|aunty|chacha|chachi|mama|mami|bua|mausi|cousin|friend|dost|saheli|boyfriend|girlfriend|fianc[eé]e?|partner|manager|boss|colleague|teacher|principal|landlord|neighbou?r|padosi|student|client|maid|driver)\s+(?:is\s+|named\s+|ka naam\s+|ki\s+|,\s*)?(\p{Lu}\p{Ll}+(?:\s+\p{Lu}\p{Ll}+)?)`, 'dg', true);
const PARTNER = edge(String.raw`(?:[Ff]riend|[Pp]artner|[Bb]oss|[Mm]anager|[Pp]adosi|[Nn]eighbou?r|[Dd]ost|[Bb]hai|[Bb]eta|[Bb]eti)\s+(\p{Lu}\p{Ll}+)`, 'dg', true);

// "Hey Aditya," at the start of a pasted message, and "Regards, Sneha Patil" at the end.
const LETTER = [
  edge(String.raw`(?:[Hh]ey|[Hh]i|[Hh]ello|[Dd]ear|[Nn]amaste)\s+(\p{Lu}\p{Ll}+(?:\s+\p{Lu}\p{Ll}+)?)(?=\s*(?:[,!\n]|ji))`, 'dg', false),
  edge(String.raw`(?:[Rr]egards|[Ss]incerely|[Ff]aithfully|[Tt]hanks|[Tt]hank you|[Yy]ours|[Dd]hanyavaad)\s*,\s*(\p{Lu}\p{Ll}+(?:\s+\p{Lu}\p{Ll}+){0,2})(?=\s*(?:[,.\n]|$))`, 'dg', false),
];

// "I work at Infosys", "Infosys me kaam karta hoon".
const COMPANY = [
  edge(String.raw`(?:work(?:s|ed|ing)?|job|intern(?:ed|ing)?|employed)\s+(?:at|for|in|with)\s+(${capitalWords})`, 'dg', true),
  edge(String.raw`(${capitalWords})\s+(?:me|mein|mai|main)\s+(?:kaam|job|naukri|internship|delivery|intern)`, 'dg', true),
  edge(String.raw`([\p{Script=Devanagari}\p{M}]+)\s+में\s+(?:काम|नौकरी|जॉब)\s+(?:कर|है)[\p{M}\p{L}]*`, 'dg', true),
];
const NOT_COMPANIES = new Set('it hr bpo ai ml ui ux i excel word english hindi java python india bharat google whatsapp instagram the a an my our main mai office company factory kisi ek घर दफ्तर ऑफिस कंपनी फैक्ट्री दुकान होटल स्कूल अस्पताल खेत शहर गाँव गांव रात दिन इस उस किसी बैंक धूप गर्मी'.split(' '));

const UNIT = '(?:saal|sal|years?|yrs?|साल|वर्ष)';
const NOW = '(?:hoon|hun|hu|hoo|हूँ|हूं)';
// The writer's own age. Every pattern has one group: the age itself.
const AGE = [
  edge(String.raw`(?:i am|i['’]?m|i just turned|i turned|i have turned|just turned|turned|turning|my age is|my age|age|aged|meri umar|meri umr|meri age|meri aayu|umar|मेरी उम्र|मेरी आयु|उम्र)\s*(?:is|:|-|just|now|only|about|almost|nearly)?\s*(\d{1,2})`, 'dgi', true),
  edge(String.raw`(\d{1,2})[ -]*(?:${UNIT}\s*)?(?:ka|ki|ke|का|की|के)\s+(?:ek\s+|एक\s+)?(?:[\p{L}\p{M}]+\s+){0,2}?${NOW}`, 'dgi', true),
  edge(String.raw`(\d{1,2})[ -]*(?:years?|yrs?)[ -]*old`, 'dgi', true),
  edge(String.raw`(\d{1,2})[ -]*${UNIT}\s+(?:ka|ki|का|की)(?!\s+(?:experience|anubhav|gap|course|contract|loan|bond|warranty|plan|time|kaam|naukri|job|lease|rent|training|अनुभव|काम|कोर्स|लोन))`, 'dgi', true),
  edge(String.raw`(\d{1,2})(?:st|nd|rd|th)?\s+(?:birthday|janamdin|जन्मदिन)`, 'dgi', false),
  edge(String.raw`(\d{1,2})\s*(?:${UNIT})?\s*${NOW}`, 'dgi', true),
  edge(String.raw`i\s*\(?\s*(\d{2})\s*[/,]?\s*(?:m|f|male|female)\)?`, 'dgi', true),
];
const YEAR = [edge(String.raw`(?:completed|finished|graduated|passed out|pass out|pass kiya|batch of)\D{0,30}?((?:19|20)\d\d)`, 'dgi', true), edge(String.raw`(?:born in|born on|janam|janm|जन्म)\D{0,20}?((?:19|20)\d\d)`, 'dgi', true), edge(String.raw`((?:19|20)\d\d)\s+(?:me|mein|में)\s+(?:paida|janam|janm|पैदा|जन्म)`, 'dgi', true)];

const LENGTH = edge(String.raw`\S+[ -]*(?:saal|sal|years?|yrs?|months?|mahine|mahino|days?|din|hours?|ghante|साल|सालों|वर्ष|महीने|महीनों|दिन|घंटे)\s*(?:se|ho\s?(?:g|ch)\S*|of|ago|pehle|purani?|purane|later|(?:ka |of )?experience|से|हो\s?(?:ग|चु)\S*|पहले|पुरान\S*|का अनुभव)`, 'yi', true);
const BEFORE_LENGTH = /(?:\bfor|\bsince|\blast|\bpast|\bpichh?le|पिछले)\s*$/i;
const NOT_AGE_AFTER = /^\s*(?:%|percent|minutes?|mins?|hours?|days?|weeks?|months?|km|kg|rs|rupees|lakh|crore|k\b|(?:st|nd|rd|th)\b(?!\s+(?:birthday|janamdin))|din|ghante|mahine|baje|दिन|घंटे|महीने|बजे)/i;

// Someone else in the message, and the writer. Whoever is mentioned last before an age is the person it belongs to.
const OTHERS = edge('(?:father|dad|papa|pita|mother|mom|mummy|maa|son|beta|bete|daughter|beti|brother|bhai|sister|behen|bahan|wife|patni|biwi|husband|pati|dada|dadi|nana|nani|grand[a-z]+|uncle|aunt[a-z]*|friend|dost|child|baby|bach+[ae]|पिता|पापा|माँ|मां|मम्मी|बेटा|बेटे|बेटी|भाई|बहन|पत्नी|पति|दादा|दादी|नाना|नानी|दोस्त|बच्चा|बच्चे|बच्ची)', 'gi', true);
const WRITER = edge("(?:i|i['’]m|main|mai|my age|meri (?:umar|umr|age)|मैं|मेरी उम्र|मेरी आयु)", 'gi', true);

const analyzer = new Analyzer({ maxInputChars: 1_000_000 });

function isLength(text: string, start: number) {
  LENGTH.lastIndex = start;
  return LENGTH.test(text) || BEFORE_LENGTH.test(text.slice(0, start));
}

/** True for the age in "mere pita 72 saal ke hain". A chatbot often needs it, and it says little about the writer. */
function isSomeoneElses(text: string, start: number) {
  const [from] = sentenceAt(text, start);
  const before = text.slice(from, start);
  const last = (r: RegExp) => Math.max(-1, ...[...before.matchAll(r)].map((m) => m.index + m[0].length));
  const after = new RegExp(String.raw`^\S+(?:\s+\S+){0,3}?\s+${NOW}(?![\p{L}\p{M}\p{N}_])`, 'iu').test(text.slice(start));
  return last(OTHERS) > last(WRITER) && !after;
}

/** Everything private in the message, in order. Words in `keep` are ones the person chose not to hide. */
export function find(text: string, keep: ReadonlySet<string> = new Set()): Found[] {
  const found: Found[] = [];
  const free = (start: number, end: number) => !found.some((f) => start < f.end && end > f.start);
  const add = (start: number, end: number, label: string) => {
    if (end > start && free(start, end)) found.push({ start, end, label, value: text.slice(start, end) });
  };
  const addAll = (patterns: RegExp[], label: string, ok: (value: string, start: number, end: number) => boolean = () => true) => {
    for (const pattern of patterns) {
      for (const m of text.matchAll(pattern)) {
        const [start, end] = (m as RegExpMatchArray & { indices: [number, number][] }).indices[m.length > 1 ? 1 : 0]!;
        if (ok(text.slice(start, end), start, end)) add(start, end, label);
      }
    }
  };

  for (const f of analyzer.analyze(text)) add(f.start, f.end, LABELS[f.entity] ?? 'private');
  addAll([INTRO], 'name', (value) => !value.toLowerCase().split(/\s+/).some((w) => NOT_NAMES.has(w)));
  addAll([RELATIVE, PARTNER, ...LETTER], 'name', (value) => !value.toLowerCase().split(/\s+/).some((w) => NOT_NAMES.has(w)));
  for (const [label, pattern] of BACKUP) addAll([pattern], label);
  addAll(YEAR, 'year');
  addAll(AGE, 'age', (value, start, end) => +value >= 5 && !isLength(text, start) && !NOT_AGE_AFTER.test(text.slice(end)) && !isSomeoneElses(text, start));
  addAll(COMPANY, 'company', (value) => !NOT_COMPANIES.has(value.toLowerCase()) && !isPlace(value));
  for (const p of findPlaces(text)) add(p.start, p.end, 'place');

  return found.filter((f) => !keep.has(f.value.toLowerCase())).sort((a, b) => a.start - b.start);
}

/** Remembers which label stands for which words, until the page is closed. It is never saved to disk. */
export class Memory {
  private labels = new Map<string, string>(); // "place:udaipur" -> "[place]"
  private words = new Map<string, string>(); // "[place]" -> "Udaipur"
  private counts = new Map<string, number>();

  label(found: Found) {
    const id = `${found.label}:${found.value.toLowerCase()}`;
    let label = this.labels.get(id);
    if (!label) {
      const n = (this.counts.get(found.label) ?? 0) + 1;
      this.counts.set(found.label, n);
      label = n === 1 ? `[${found.label}]` : `[${found.label} ${n}]`;
      this.labels.set(id, label);
      this.words.set(label, found.value);
    }
    return label;
  }

  hide(text: string, found: Found[]) {
    let out = '', at = 0;
    for (const f of found) {
      out += text.slice(at, f.start) + this.label(f);
      at = f.end;
    }
    return out + text.slice(at);
  }

  /** Puts the real words back. It also accepts labels the chatbot changed a little, such as "[Place]". */
  restore(text: string) {
    if (!this.words.size || !text.includes('[')) return text;
    const all = [...this.words.keys()].map((l) => escape(l.slice(1, -1)).replace(/ /g, '[ _]')).join('|');
    return text.replace(new RegExp(String.raw`\[(${all})\]`, 'gi'), (whole, inner: string) => this.words.get(`[${inner.toLowerCase().replace(/_/g, ' ')}]`) ?? whole);
  }

  get size() {
    return this.words.size;
  }
}
