/**
 * @file Build the page and configure its tests.
 */

import react from '@vitejs/plugin-react';
import {defineConfig} from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  // Serve every font as a file: nginx forbids the ones inside the styles.
  build: {assetsInlineLimit: 0},
  test: {
    environment: 'jsdom',
    restoreMocks: true,
    unstubGlobals: true,
  },
});
