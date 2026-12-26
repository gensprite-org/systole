#!/usr/bin/env node
// Runs a test with its games in a real browser: `node tests/in-tabs.cjs tests/commands.sh coins` makes every `systole start` in there
// one with `--web`, and opens its tab. Needs bin/systole, `blood` on the PATH, and Playwright with its Chromium. Not for Windows.
const { chromium } = require('playwright')
const { spawn } = require('child_process')
const fs = require('fs'), os = require('os'), path = require('path')

const home = path.join(__dirname, '..')
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'systole-tabs-'))
// See tests/browser.cjs.
const args = ['--enable-unsafe-webgpu', '--ignore-gpu-blocklist', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--enable-features=Vulkan', '--use-vulkan=swiftshader', '--disable-vulkan-surface']

async function main() {
  const script = (name, text) => { const file = path.join(temporary, name); fs.writeFileSync(file, `#!/bin/sh\n${text}\n`, { mode: 0o755 }); return file }
  const addresses = path.join(temporary, 'addresses')
  fs.writeFileSync(addresses, '')
  const env = {
    ...process.env,
    SYSTOLE_IN_TAB: 'yes',
    SYSTOLE_BROWSER: script('open', `echo "$1" >> '${addresses}'`),
    SYSTOLE_UNDER_TEST: script('systole', `if [ "$1" = start ]; then shift; set -- start --web "$@"; fi\nexec '${path.join(home, 'bin/systole')}' "$@"`),
  }
  const browser = await chromium.launch({ args })
  let read = 0
  const open = async url => {
    // Drawing without a graphics card is slow, so the pages are small.
    const page = await browser.newPage({ viewport: { width: 160, height: 90 } })
    page.on('pageerror', e => console.log(`page error: ${e.message}`))
    await page.goto(url)
    await page.waitForFunction(() => document.querySelector('#trouble').textContent.startsWith('The session'), null, { timeout: 0 })
    await page.close()
  }
  const watch = setInterval(() => {
    const lines = fs.readFileSync(addresses, 'utf8').split('\n').slice(0, -1)
    for (; read < lines.length; read++) open(lines[read]).catch(e => { if (!done) console.log(`a tab failed: ${e.message}`) })
  }, 50)
  let done = false
  const code = await new Promise((good, fail) => { const p = spawn(process.argv[2], process.argv.slice(3), { env, stdio: 'inherit' }); p.on('error', fail); p.on('close', good) })
  done = true
  clearInterval(watch)
  await browser.close()
  fs.rmSync(temporary, { recursive: true, force: true })
  process.exit(code ?? 1)
}

main().catch(e => { console.error(e); process.exit(1) })
