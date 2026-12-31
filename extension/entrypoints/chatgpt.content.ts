import { defineContentScript } from 'wxt/utils/define-content-script';
import { guard } from '../src/guard';
import { Memory } from '../src/hide';
import { Note } from '../src/note';
import { Replies } from '../src/replies';
import { follow, keepWord } from '../src/settings';

export default defineContentScript({
  matches: ['https://chatgpt.com/*'],
  runAt: 'document_start',
  main() {
    const memory = new Memory();
    const replies = new Replies(memory);
    const note = new Note((word) => void keepWord(word));
    guard({ memory, note, replies, settings: follow() });
    replies.watch();
  },
});
