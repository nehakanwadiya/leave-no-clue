import { defineConfig } from 'wxt';

export default defineConfig({
  vite: () => ({ build: { modulePreload: false } }),
  manifest: {
    name: 'Leave No Clue',
    description: 'Hides your name, numbers and places before you send a message to ChatGPT. Works inside your browser.',
    // The only permission is saving your settings. The extension can read chatgpt.com and no other site.
    permissions: ['storage'],
    action: { default_title: 'Leave No Clue' },
  },
});
