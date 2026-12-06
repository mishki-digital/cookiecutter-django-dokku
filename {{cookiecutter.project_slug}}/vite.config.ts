import {defineConfig} from 'vite';

export default defineConfig({
    root: 'web/static',
    server: {
        open: "http://localhost:8000",
        // The port Django expects this frontend on (VITE_APPS in
        // web/settings/sections/vite.py). Fail instead of moving to another one.
        port: 9000,
        strictPort: true,
        hmr: {
            overlay: true,
            timeout: 2000,
        },
        watch: {
            usePolling: true,
            interval: 1000,
            ignored: ['data', 'local', '.idea', 'web/apps', 'web/locale', 'web/dist'],
        },
    },
    css: {
        devSourcemap: true,
        preprocessorOptions: {
            scss: {
                // lets any scss file @use "mixins" or "variables" without a relative path
                loadPaths: ["web/static/styles"],
            },
        },
    },
    build: {
        outDir: 'dist/',
        emptyOutDir: true,
        manifest: true, // Generate manifest.json for Django integration
        rollupOptions: {
            input: {
                main: "web/static/index.js",
                ckeditor: "web/static/styles/ckeditor.scss",
                print: "web/static/styles/print.scss",
            },
            output: {
                assetFileNames: (assetInfo) => {
                    const name = assetInfo.name ?? '';
                    if (name.includes('ckeditor')) return 'ckeditor.css';
                    if (name.includes('print')) return 'print.css';
                    return 'main.[ext]';
                },
                entryFileNames: (chunkInfo) => {
                    return 'main.js';
                },
            }
        },
    },
})