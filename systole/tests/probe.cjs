// For a while only: how long a new page waits for each step of its start while another one plays, and whether the other one still draws.
const { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path')
const { launch } = require('./launch.cjs')
const home = path.join(__dirname, '..'), TIMES = +(process.env.TIMES ?? 20), LIMIT = 25000

function watchSteps() {
  window.steps = {}; window.frames = 0
  const time = (o, name) => { const f = o[name]; o[name] = function (...a) { const at = performance.now(), key = name; steps[key] = -Math.round(at); const p = f.apply(this, a); p.then(() => { steps[key] = Math.round(performance.now() - at) }, () => { steps[key] = 'refused' }); return p } }
  time(GPU.prototype, 'requestAdapter'); time(GPUAdapter.prototype, 'requestDevice'); time(WebAssembly, 'compile')
  const submit = GPUQueue.prototype.submit; GPUQueue.prototype.submit = function (...a) { window.queueOf = this; return submit.apply(this, a) }
  const raf = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => raf(t => { frames++; f(t) })
}
// At most so many pictures a second.
const paced = () => { const raf = window.requestAnimationFrame.bind(window); let last = 0; const later = f => raf(t => { if (t - last < 66) return later(f); last = t; f(t) }); window.requestAnimationFrame = later }
// Never a picture before the last one is done.
const gated = () => { const raf = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = f => { const q = window.queueOf; if (q) q.onSubmittedWorkDone().then(() => raf(f)); else raf(f) } }
// Never more than two pictures that aren't done.
const twice = () => { const raf = window.requestAnimationFrame.bind(window); let open = 0; const later = f => raf(t => { if (open >= 2) return later(f); f(t); if (window.queueOf) { open++; queueOf.onSubmittedWorkDone().then(() => open--) } }); window.requestAnimationFrame = later }

async function main() {
  const to = fs.mkdtempSync(path.join(os.tmpdir(), 'probe-'))
  const server = spawn(path.join(home, 'bin/systole'), ['export', path.join(home, 'tests/players'), '--web', '--serve', '--to', to], { stdio: ['ignore', 'pipe', 'inherit'] })
  const url = await new Promise(done => { let s = ''; server.stdout.on('data', d => { s += d; if (s.includes('\n')) done(JSON.parse(s).data.url) }) })
  for (const [name, more, size] of [['nobody plays', null], ['one plays', []], ['one plays, 320x180', [], [320, 180]], ['one plays, at most 15 pictures a second', [paced]], ['one plays, one picture at a time', [gated]], ['one plays, two pictures at a time', [twice]], ['one plays, again', []]]) {
    const browser = await launch(), open = async (address, scripts = [], [width, height] = [160, 90]) => {
      const page = await browser.newPage(); await page.setViewportSize({ width, height }); await page.addInitScript(watchSteps); for (const s of scripts) await page.addInitScript(s)
      await page.goto(address); return page
    }
    const one = more && await open(url, more, size)
    if (one) await one.waitForFunction(() => frames > 5, null, { timeout: 60000 })
    const took = [], stuck = []; let drew = 0; const began = Date.now()
    for (let i = 0; i < TIMES && stuck.length < 3; i++) {
      const before = one ? await one.evaluate(() => frames) : 0, at = Date.now(), page = await open(`${url}?room=${encodeURIComponent('http://example.com')}`)
      const ok = await page.waitForFunction(() => document.querySelector('#trouble').textContent !== '', null, { polling: 50, timeout: LIMIT }).then(() => true, () => false)
      const n = one ? await one.evaluate(() => frames) : 0; drew += n - before
      if (ok) took.push(Date.now() - at); else {
        const what = JSON.stringify(await page.evaluate(() => steps)); let freed = ''
        // Does it go on when the other one stops drawing?
        if (one) { await one.evaluate(() => { window.raf0 = window.requestAnimationFrame; window.kept = []; window.requestAnimationFrame = f => kept.push(f) }); const t = Date.now(); const goes = await page.waitForFunction(() => document.querySelector('#trouble').textContent !== '', null, { polling: 50, timeout: LIMIT }).then(() => true, () => false); freed = goes ? `went on ${Date.now() - t} ms after the other stopped drawing` : 'stayed stuck after the other stopped drawing'; await one.evaluate(() => { window.requestAnimationFrame = raf0; kept.splice(0).forEach(f => raf0(f)) }) }
        stuck.push(`${what}, ${n - before} pictures of the other meanwhile, ${freed}`)
      }
      await page.close()
    }
    took.sort((a, b) => a - b)
    console.log(`${name}: ${took.length} started, median ${took[took.length >> 1]} ms, most ${took.at(-1)} ms, ${stuck.length} stuck; the other drew ${(drew * 1000 / (Date.now() - began)).toFixed(1)} a second`)
    for (const s of stuck) console.log(`  stuck: ${s}`)
    await browser.close()
  }
  server.kill(); fs.rmSync(to, { recursive: true, force: true })
}
main().then(() => process.exit(0), e => { console.log(e); process.exit(1) })
