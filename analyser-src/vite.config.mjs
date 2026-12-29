import path from 'node:path';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react-swc';

const here = import.meta.dirname;
const own = (name) => path.join(here, 'src/standalone', name);
export default defineConfig({
  base: './',
  publicDir: false,
  plugins: [react()],
  resolve: {
    alias: [
      { find: '@/config/apiBase', replacement: own('apiBase.ts') },
      { find: '@/components/DataCurrency', replacement: own('DataCurrency.tsx') },
      { find: '@/hooks/useSEO', replacement: own('useSEO.ts') },
      { find: '@', replacement: path.join(here, 'src') },
    ],
  },
  build: {
    outDir: 'standalone-dist', emptyOutDir: true, assetsDir: 'assets', target: 'es2020',
    rollupOptions: { input: path.join(here, 'analyser.html') },
  },
});
