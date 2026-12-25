// Builds the page template. `leadfunnel run` then puts the data in and writes docs/index.html.
import { build } from 'esbuild'
import { readFileSync, writeFileSync } from 'fs'
const r = await build({ entryPoints: ['web/main.js'], bundle: true, minify: true, write: false, format: 'iife' })
const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script'), font = (n, f) => `@font-face{font-family:${n};font-weight:300 800;font-display:swap;src:url(data:font/woff2;base64,${readFileSync(`web/fonts/${f}.woff2`, 'base64')}) format("woff2")}`
writeFileSync('src/leadfunnel/leads_template.html', readFileSync('web/index.html', 'utf8').replace('/*BASE*/', () => font('Head', 'head') + font('Body', 'body') + readFileSync('web/base.css', 'utf8')).replace('<!--APP-->', () => `<script>\nconst D = /*DATA*/null;\n${js}</script>`))
