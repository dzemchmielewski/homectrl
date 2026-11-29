import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' lets the static build be served from any path or file server.
export default defineConfig({ base: './', plugins: [react()] });
