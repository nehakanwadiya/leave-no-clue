/** Tests the real extension in a real browser, on a pretend ChatGPT page. The real ChatGPT is never opened. */
import { createHash } from 'node:crypto';
import path from 'node:path';
import { type BrowserContext, chromium, expect, type Page, test as base } from '@playwright/test';
import { buildSync } from 'esbuild';

const FOLDER = path.resolve('.output/chrome-mv3');
const script = buildSync({ entryPoints: ['tests/browser/pretend-chat.ts'], bundle: true, write: false, format: 'iife' }).outputFiles[0]!.text;
const html = `<!doctype html><meta charset="utf-8"><title>Pretend chat</title><style>#prompt-textarea{white-space:pre-wrap;border:1px solid;min-height:40px}</style>
<main></main><form><button aria-label="Send">Send it</button></form><script>${script}</script>`;
const id = createHash('sha256').update(FOLDER, process.platform === 'win32' ? 'utf16le' : 'utf8').digest('hex').slice(0, 32).replace(/./g, (c) => 'abcdefghijklmnop'[parseInt(c, 16)]!);

interface Chat { context: BrowserContext; sent: string[]; outside: string[]; open: (options?: string) => Promise<Page> }

const test = base.extend<{ chat: Chat }>({
  chat: async ({}, use) => {
    const context = await chromium.launchPersistentContext('', { channel: 'chromium', args: [`--disable-extensions-except=${FOLDER}`, `--load-extension=${FOLDER}`] });
    const sent: string[] = [], outside: string[] = [];
    await context.route(/^https?:/, (route) => {
      const url = new URL(route.request().url());
      if (url.host !== 'chatgpt.com') {
        outside.push(url.href);
        return route.abort();
      }
      if (route.request().method() === 'POST') {
        sent.push(JSON.parse(route.request().postData()!).words);
        return route.fulfill({ json: {} });
      }
      return route.fulfill({ contentType: 'text/html', body: html });
    });
    await use({
      context, sent, outside,
      open: async (options = 'box=rich') => {
        const page = await context.newPage();
        await page.goto(`https://chatgpt.com/?${options}`);
        return page;
      },
    });
    expect(outside).toEqual([]); // the extension never talks to any other site
    await context.close();
  },
});

const box = (page: Page) => page.locator('form').locator('#prompt-textarea, textarea');
const write = async (page: Page, text: string) => {
  await box(page).first().click();
  await page.keyboard.insertText(text);
};
const PRIVATE = 'Mera naam Kavita hai, 34 saal ki hoon, Udaipur me beauty parlour chala rahi hoon. UPI kavita@fakebank hai.';
const SAFE = 'Mera naam [name] hai, [age] saal ki hoon, [place] me beauty parlour chala rahi hoon. UPI [upi id] hai.';

for (const kind of ['rich', 'plain']) {
  test(`${kind} box: Enter sends only the safe message`, async ({ chat }) => {
    const page = await chat.open(`box=${kind}`);
    await write(page, PRIVATE);
    await page.keyboard.press('Enter');
    await expect.poll(() => chat.sent).toEqual([SAFE]);
    await expect(page.locator('leave-no-clue')).toBeAttached();
  });

  test(`${kind} box: the Send button sends only the safe message`, async ({ chat }) => {
    const page = await chat.open(`box=${kind}`);
    await write(page, PRIVATE);
    await page.locator('form button').click();
    await expect.poll(() => chat.sent).toEqual([SAFE]);
  });

  test(`${kind} box: a message with nothing private is sent as it is`, async ({ chat }) => {
    const page = await chat.open(`box=${kind}`);
    await write(page, 'What are the best places to visit in Jaipur?');
    await page.keyboard.press('Enter');
    await expect.poll(() => chat.sent).toEqual(['What are the best places to visit in Jaipur?']);
    await expect(page.locator('leave-no-clue')).not.toBeAttached();
  });

  test(`${kind} box: Hindi, emoji and several lines`, async ({ chat }) => {
    const page = await chat.open(`box=${kind}`);
    await write(page, '😀 मेरा नाम सीता है।');
    await page.keyboard.press('Shift+Enter');
    await page.keyboard.insertText('मैं लखनऊ में रहती हूँ, नंबर 9000000022');
    await page.keyboard.press('Shift+Enter');
    await page.keyboard.insertText('गर्मी में क्या पहनूँ? 😀');
    await page.keyboard.press('Enter');
    await expect.poll(() => chat.sent).toEqual(['😀 मेरा नाम [name] है।\nमैं [place] में रहती हूँ, नंबर [phone no]\nगर्मी में क्या पहनूँ? 😀']);
  });
}

test('pressing Enter many times sends one safe message', async ({ chat }) => {
  const page = await chat.open();
  await write(page, PRIVATE);
  await Promise.all([1, 2, 3, 4].map(() => page.keyboard.press('Enter')));
  await expect.poll(() => chat.sent.length).toBe(1);
  await page.waitForTimeout(400);
  expect(chat.sent).toEqual([SAFE]);
});

test('the reply shows the real words, but only on this screen', async ({ chat }) => {
  const page = await chat.open();
  await write(page, 'I am Joseph, I live in Pune. Write a bio.');
  await page.keyboard.press('Enter');
  await expect(page.locator('[data-message-author-role=assistant]')).toHaveText('Sure! I used Joseph and Pune. Done.');
  await expect(page.locator('[data-message-author-role=user]')).toHaveText('I am [name], I live in [place]. Write a bio.');
  await write(page, 'I moved, now I live in Surat and not in Pune.');
  await page.keyboard.press('Enter');
  await expect(page.locator('[data-message-author-role=assistant]').last()).toHaveText('Sure! I used Surat and Pune. Done.');
  expect(chat.sent[1]).toBe('I moved, now I live in [place 2] and not in [place].');
});

test('replies in an old chat are left alone', async ({ chat }) => {
  const page = await chat.open();
  await write(page, 'I live in Pune.');
  await page.keyboard.press('Enter');
  await expect.poll(() => chat.sent.length).toBe(1);
  await page.evaluate(() => (window as any).oldChat());
  await page.waitForTimeout(200);
  await expect(page.locator('[data-message-author-role=assistant]').last()).toHaveText('You live in [place].');
});

test('details added while changing an older message are hidden too', async ({ chat }) => {
  const page = await chat.open();
  await page.evaluate(() => {
    const edit = document.createElement('div');
    edit.innerHTML = '<textarea id="edit"></textarea><button id="save">Send</button>';
    document.querySelector('main')!.append(edit);
    edit.querySelector('#save')!.addEventListener('click', () =>
      fetch('/edit', { method: 'POST', body: JSON.stringify({ words: edit.querySelector('textarea')!.value }) }));
  });
  await write(page, 'a new message I have not finished');
  await page.locator('#edit').fill('Hi, I live in Pune.');
  await page.locator('#save').click();
  await expect.poll(() => chat.sent).toEqual(['Hi, I live in [place].']);
});

test('text that is typed but not sent never leaves the browser', async ({ chat }) => {
  const page = await chat.open();
  await write(page, PRIVATE);
  await page.waitForTimeout(300);
  expect(chat.sent).toEqual([]);
  await expect(box(page)).toHaveText(PRIVATE);
});

test('if the details cannot be hidden, nothing is sent', async ({ chat }) => {
  const page = await chat.open('box=rich&stubborn=1');
  await write(page, PRIVATE);
  await page.keyboard.press('Enter');
  await expect(page.locator('leave-no-clue')).toBeAttached();
  await page.waitForTimeout(500);
  expect(chat.sent).toEqual([]);
  const { width, height } = page.viewportSize()!;
  await page.mouse.click(width - 220, height - 37); // "Send it without hiding", which only a person can press
  await expect.poll(() => chat.sent).toEqual([PRIVATE]);
});

test("the page can't read the card with the real words", async ({ chat }) => {
  const page = await chat.open();
  await write(page, PRIVATE);
  await page.keyboard.press('Enter');
  await expect(page.locator('leave-no-clue')).toBeAttached();
  expect(await page.evaluate(() => {
    const card = document.querySelector('leave-no-clue')!;
    return [card.shadowRoot, card.outerHTML];
  })).toEqual([null, '<leave-no-clue></leave-no-clue>']);
});

test('the switch turns it off and on, and kept words can be hidden again', async ({ chat }) => {
  const popup = await chat.context.newPage();
  await popup.goto(`chrome-extension://${id}/popup.html`);
  const page = await chat.open();
  await popup.evaluate(() => (globalThis as any).chrome.storage.local.set({ keep: ['pune'] }));
  await popup.reload();
  await write(page, 'I live in Pune, call 90000 00011');
  await page.keyboard.press('Enter');
  await expect.poll(() => chat.sent).toEqual(['I live in Pune, call [phone no]']);
  await popup.getByRole('button', { name: 'Hide again' }).click();
  await expect(popup.getByText('Words you chose')).toBeHidden();
  await popup.getByRole('switch').uncheck();
  await expect(popup.getByRole('status')).toHaveText(/^Off/);
  await write(page, 'I live in Pune');
  await page.keyboard.press('Enter');
  await expect.poll(() => chat.sent[1]).toBe('I live in Pune');
  await popup.getByRole('switch').check();
  await page.waitForTimeout(100);
  await write(page, 'I live in Pune!');
  await page.keyboard.press('Enter');
  await expect.poll(() => chat.sent[2]).toBe('I live in [place]!');
});
