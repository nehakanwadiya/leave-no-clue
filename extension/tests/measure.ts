/** Shows how the rules do on all test messages: npm run measure */
import { find, Memory } from '../src/hide';
import fresh from './unit/new-messages.json';
import old from './unit/old-messages.json';

interface Message { id: number; text: string; go?: string[]; stay?: string[]; must_go?: string[]; must_stay?: string[]; file?: string }
const counts: Record<string, { messages: number; 'nothing private left': number; 'nothing useful lost': number }> = {};
for (const m of [...old, ...fresh] as Message[]) {
  const safe = new Memory().hide(m.text, find(m.text));
  const has = (w: string) => safe.toLowerCase().includes(w.toLowerCase());
  const left = (m.go ?? m.must_go ?? []).filter(has), lost = (m.stay ?? m.must_stay ?? []).filter((w) => !has(w));
  const group = (counts[m.file ? 'old messages' : 'new messages'] ??= { messages: 0, 'nothing private left': 0, 'nothing useful lost': 0 });
  group.messages++;
  if (!left.length) group['nothing private left']++;
  if (!lost.length) group['nothing useful lost']++;
  if (left.length || lost.length) console.log(m.id, 'left:', left.join(', ') || '-', '| lost:', lost.join(', ') || '-', '|', safe);
}
console.table(counts);
