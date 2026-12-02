import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' so the app works from https://<user>.github.io/rwt-jobs/
export default defineConfig({ plugins: [react()], base: './' });
