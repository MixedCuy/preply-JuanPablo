import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
export default defineConfig({
  envDir: '..',
  plugins: [react()],
  // Plotly's browser bundle expects Node's `global` name in one dependency.
  // Map it to the standard browser global so the app can mount in Vite.
  define: { global: 'globalThis' },
})
