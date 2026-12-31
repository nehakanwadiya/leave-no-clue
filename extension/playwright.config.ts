import { defineConfig } from '@playwright/test';

export default defineConfig({ testDir: 'tests/browser', fullyParallel: true, workers: 3, timeout: 20_000, reporter: 'list', outputDir: '.output/test-results' });
