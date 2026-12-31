/**
 * Finds places that say where the writer is. "I live in Jaipur" is private, but "best places to visit in Jaipur" is
 * a question about Jaipur, and hiding it would make the answer useless.
 */
import list from './places.json';
import { capitalWords, edge, sentenceAt } from './text';

const SURE = new Set(list.sure);
const CAPITAL = new Set(list.capital);
const LONGEST = 4; // words in a place name

const WRITER = edge("(?:this is|i|i['’]m|i['’]ve|my|our|we|we['’]re|main|mai|mera|meri|mere|mujhe|hum|hamara|hamari|hamare|humara|humari|hoon|hun|hu|मैं|मेरा|मेरी|मेरे|मुझे|हम|हमारा|हमारी|हमारे|हूँ|हूं)", 'i', true);
const HOME = edge("(?:live|lives|living|stay|staying|stays|reside|residing|from|based|settled|born|grew|hometown|work|works|working|job|run|running|own|sell|selling|teach|teaching|study|studying|cook|drive|shop|office|home|house|clinic|business|store|school|college|hostel|flat|rent|rented|area|locality|address|village|am|rehta|rehti|rahta|rahti|rehte|rahte|raheta|hoon|hun|hu|chalata|chalati|chala|bechta|bechti|sikhata|sikhati|padhta|padhti|padhata|padhati|karta|karti|kaam|naukri|dukaan|dukan|ghar|gaon|kamra|kiraye|रहता|रहती|रहते|हूँ|हूं|चलाता|चलाती|बेचता|बेचती|सिखाता|सिखाती|पढ़ाता|पढ़ाती|पढ़ता|पढ़ती|करता|करती|काम|नौकरी|दुकान|घर|गाँव|गांव|स्कूल|कॉलेज|ऑफिस|दफ्तर)", 'gi', true);
// The message asks about the place, so the chatbot needs to know it.
const ASKING = edge("(?:visit|visiting|trip|travel|travelling|traveling|tour|tourist places|itinerary|vacation|holiday|flights?|route|about|notes|essay|article|battle|war|explain|news|culture|map|distance|weather|history|capital|population|famous|best|things to do|places to|find|looking for|search|move to|moving to|shift to|shifting to|relocate|go to|going to|plan|ghumne|ghoomne|ghumna|jaana|jana|jaane|jane|jaunga|jaungi|mausam|dhund\\S*|itihas|घूमने|घूमना|के बारे|निबंध|युद्ध|लड़ाई|यात्रा|जाना|जाने|मौसम|इतिहास|ढूंढ\\S*)", 'gi', true);

const KIND = '[Tt]emple|[Bb]each|[Rr]oad|[Ss]treet|[Cc]hauraha|[Cc]howk|[Gg]hat|[Aa]irport|[Ss]tation|[Bb]az+a+r|[Mm]arket|[Gg]arden|[Pp]alace|[Pp]ark|[Gg]ate|[Nn]agar|[Cc]olony|[Mm]andir|[Mm]ahal|[Mm]inar|[Mm]emorial|[Aa]shram|[Ff]ort|Drive|[Ll]ake|[Ss]chool|[Cc]ollege|[Uu]niversity|[Ii]nstitute|[Aa]cademy|[Hh]ospital|[Mm]all|[Ss]ociety|[Aa]partments?|[Ll]ayout|[Vv]ihar|[Ee]nclave|[Aa]rea|[Vv]illage|[Dd]istrict|City|Town';
const KIND_HINDI = 'घाट|बाज़ार|बाजार|मंदिर|रोड|चौक|नगर|स्टेशन|महल|किला|किले|मीनार|ड्राइव|पार्क|कॉलोनी|आश्रम|स्तूप|झील|दुकान';
// "I live in Kothrud", "near Hawa Mahal", "a garage close to Victoria Memorial".
const NEAR = edge(String.raw`(?:(?:live|lives|living|stay|staying|reside|residing|based|settled|born|grew up)\s+(?:in|at|near|around)|(?:flat|house|home|office|shop|store|clinic|hostel|school|college|factory|farm)\s+is\s+(?:in|at|near)|i am from|i['’]?m from|near|beside|opposite|behind|next to|close to|outside)\s+(?:the\s+)?(${capitalWords})`, 'dg', true);
// "Marina Beach", "Mall Road", "St. Xavier's School".
const NAMED = edge(String.raw`((?:\p{Lu}[\p{L}\p{N}'’]*\.?\s+){1,3}(?:${KIND}))`, 'dg', true);
// "Hawa Mahal ke paas", "Ameerpet me rehti hoon".
const PASS = edge(String.raw`(${capitalWords})\s+(?:ke|ki)\s+(?:paas|pass|saamne|samne|bagal|peeche|piche|nazdeek|najdik)`, 'dg', true);
// "Zirakpur me dance sikhati hoon", "Ameerpet ke ek hostel me". Not at the start of a sentence, where every word has a capital.
const HINGLISH = edge(String.raw`(${capitalWords})\s+(?:me|mein|mai|se|(?:ke|ki)\s+(?:ek|paas|pass))`, 'dg', true);
// "in Lower Parel": two or more words with capital letters.
const TWO_WORDS = edge(String.raw`(?:in|at|from)\s+(?:the\s+)?(\p{Lu}\p{Ll}+(?:\s+\p{Lu}\p{Ll}+){1,3})`, 'dg', true);
// "मैं अस्सी घाट के पास", "हवा महल के सामने".
const HINDI_LIVE = edge(String.raw`([\p{Script=Devanagari}\p{M}]+)\s+में\s+(?:(?:किराए|किराये)\s+(?:पर|से)\s+)?(?:रहता|रहती|रहते)`, 'dg', true);
// "रिम्स में जूनियर डॉक्टर हूँ", but not "सुबह में जल्दी उठती हूँ".
const HINDI_JOB = edge(String.raw`([\p{Script=Devanagari}\p{M}]+)\s+में\s+(?:[\p{Script=Devanagari}\p{M}]+\s+)?[\p{Script=Devanagari}\p{M}]+(?<!ता|ती|ते|रहा|रही|गया|गई)\s+(?:हूँ|हूं)`, 'dg', true);
const HINDI_NAMED = edge(String.raw`([\p{Script=Devanagari}\p{M}]+\s+(?:घाट|चौक|नगर|महल|मीनार|ड्राइव|आश्रम|स्तूप|झील|कॉलोनी|स्टेशन|रोड))\s+(?:पर|के|में|से|की)`, 'dg', true);
// "मेरठ के सदर बाज़ार में": a place inside a place we already know.
const HINDI_INSIDE = edge(String.raw`([\p{Script=Devanagari}\p{M}]+\s+(?:${KIND_HINDI}))\s+(?:में|पर|के|से)`, 'dg', true);
const HINDI_NEAR = edge(String.raw`([\p{Script=Devanagari}\p{M}]+(?:\s+(?:${KIND_HINDI}))?)\s+के\s+(?:पास|सामने|बगल|पीछे|नज़दीक|नजदीक)`, 'dg', true);

const NOT_PLACES = new Set(`i the my our a an me main mai mera meri mere hum english hindi india bharat shop market home house school college hostel hospital clinic
office mall hotel airport station monday tuesday wednesday thursday friday saturday sunday diwali holi eid upsc ssc neet jee btech mba bed upi gst otp
instagram whatsapp facebook youtube google chatgpt excel word papa mummy maa
garmi sardi dukaan dukan ghar shehar gaon class chutti kal aaj subah raat din baad office english hinglish python java react maths physics chemistry biology
science history geography economics commerce accounts coding photoshop canva tally powerpoint january february march april may june july august september october november december
government sarkari private local new old big small nearby which what how can please hi hello dear sir madam yes no this that these those and or so but if when where why
swiggy zomato uber ola amazon flipkart
के एक पुराने पुरानी बड़े बड़ी नए नई छोटे छोटी सरकारी रेलवे बस मेन गरीबी डर दर्द तनाव
दुकान घर स्कूल कॉलेज हॉस्टल अस्पताल बाज़ार बाजार ऑफिस होटल मंदिर खेत गाँव गांव शहर सड़क रोड नदी स्टेशन पार्क उन इन उस इस मेरे हमारे अपने उसके इसके किसी सब आप लोगों बच्चों`.split(/\s+/));

const AREA = new RegExp(String.raw`(?<=\s)(${capitalWords}),\s*$`, 'u');

interface Span { start: number; end: number }

export function isPlace(words: string) {
  const w = words.toLowerCase().replace(/['’]s$/, '');
  return SURE.has(w) || (CAPITAL.has(w) && /^\p{Lu}/u.test(words));
}

/** Is this place about the writer, or is the message asking about the place itself? If we can't tell, hide it: the person can always keep it. */
function aboutWriter(text: string, { start, end }: Span) {
  const [from, to] = sentenceAt(text, start);
  const sentence = text.slice(from, to);
  if (!WRITER.test(sentence) && !(WRITER.test(text) && sentence.match(HOME))) return false;
  const nearest = (r: RegExp) => Math.min(Infinity, ...[...sentence.matchAll(r)]
    .map((m) => [from + m.index, from + m.index + m[0].length] as const)
    .filter(([s, e]) => e <= start || s >= end)
    .map(([s, e]) => (e <= start ? start - e : s - end)));
  const home = nearest(HOME), asking = nearest(ASKING);
  return asking === Infinity || home <= asking;
}

export function findPlaces(text: string): Span[] {
  const spans: Span[] = [];
  const words = [...text.matchAll(/[\p{L}\p{M}'’]+/gu)].map((m) => ({ start: m.index, end: m.index + m[0].length }));
  for (let i = 0; i < words.length; i++) {
    for (let n = Math.min(LONGEST, words.length - i); n > 0; n--) {
      const span = { start: words[i]!.start, end: words[i + n - 1]!.end };
      if (isPlace(text.slice(span.start, span.end))) {
        // "Kothrud, Pune": the area just before a known city.
        const area = AREA.exec(text.slice(0, span.start));
        const start = area ? trim(text, area.index, span.start) : span.start;
        spans.push(area && !NOT_PLACES.has(area[1]!.toLowerCase()) ? { start, end: span.end } : span);
        i += n - 1;
        break;
      }
    }
  }
  for (const m of text.matchAll(HINDI_INSIDE)) {
    const before = spans.find((s) => /^\s+(?:के|की|में)\s+$/.test(text.slice(s.end, m.index)));
    if (before) spans.push({ start: m.index, end: (m as RegExpMatchArray & { indices: [number, number][] }).indices[1]![1] });
  }
  for (const pattern of [NEAR, NAMED, PASS, HINGLISH, TWO_WORDS, HINDI_LIVE, HINDI_JOB, HINDI_NAMED, HINDI_NEAR]) {
    for (const m of text.matchAll(pattern)) {
      const [from, end] = (m as RegExpMatchArray & { indices: [number, number][] }).indices[1]!;
      const start = trim(text, from, end);
      const words = text.slice(start, end).trim().split(/\s+/);
      if (start >= end || (words.length === 1 && GENERIC.test(words[0]!)) || words.every((w) => NOT_PLACES.has(w.toLowerCase()) && !/^\p{Lu}/u.test(w))) continue;
      if (words.length === 1 && NOT_PLACES.has(words[0]!.toLowerCase())) continue;
      if (pattern === HINGLISH && (/^\p{Lu}+$/u.test(words.join('')) || start === firstLetter(text, start))) continue;
      spans.push({ start, end });
    }
  }
  return join(text, spans.filter((s) => s.end > s.start && aboutWriter(text, s)));
}

const GENERIC = new RegExp(`^(?:${KIND}|${KIND_HINDI})$`, 'u');
// Words that only have a capital letter because a sentence starts there: "Main Taj Mahal" becomes "Taj Mahal".
const STARTERS = new Set('i the my our a an main mai mera meri mere hum hamara hamari hamare in at from near is are was hi hello and aur kal aaj government sarkari private local new old big small के की एक मैं हम मेरा मेरी मेरे'.split(' '));

function trim(text: string, start: number, end: number) {
  for (;;) {
    const first = /^[\p{L}\p{M}'’]+\s+/u.exec(text.slice(start, end));
    if (!first || !STARTERS.has(first[0].trim().toLowerCase())) return start;
    start += first[0].length;
  }
}

/** Where the first word of this sentence starts. */
function firstLetter(text: string, at: number) {
  const [from] = sentenceAt(text, at);
  return from + (/^[^\p{L}]*/u.exec(text.slice(from))?.[0].length ?? 0);
}

/** "Sabarmati" next to "Ashram", or "Kothrud, Pune", is one place and not two. */
function join(text: string, spans: Span[]) {
  const out: Span[] = [];
  for (const s of spans.sort((a, b) => a.start - b.start || b.end - a.end)) {
    const last = out.at(-1);
    if (last && s.start <= last.end) last.end = Math.max(last.end, s.end);
    else if (last && /^[\s,]*$/.test(text.slice(last.end, s.start))) last.end = s.end;
    else out.push({ ...s });
  }
  return out;
}
