#!/usr/bin/env node
// Does what a player does with the tab of `systole start --web`: keys, mouse, closing it, opening it twice.
// Needs bin/systole, `blood` on the PATH, and Playwright with its Chromium. Run from anywhere: node tests/tab.cjs
// What commands do with a game in a tab is tested with `node tests/in-tabs.cjs tests/commands.sh coins`, and so on.
const { chromium } = require('playwright')
const { spawn } = require('child_process')
const fs = require('fs'), os = require('os'), path = require('path')

const home = path.join(__dirname, '..')
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'systole-tab-'))
// See tests/browser.cjs.
const args = ['--enable-unsafe-webgpu', '--ignore-gpu-blocklist', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--enable-features=Vulkan', '--use-vulkan=swiftshader', '--disable-vulkan-surface']
let checks = 0, wrong = 0
const check = (what, good, seen) => { checks++; if (!good) { wrong++; console.log(`WRONG: ${what}${seen === undefined ? '' : `: ${typeof seen === 'string' ? seen : JSON.stringify(seen)}`.slice(0, 600)}`) } }

// This test opens the tabs itself. A game that hangs is given up after 4 seconds.
const env = { ...process.env, TMPDIR: temporary, SYSTOLE_BROWSER: 'off', SYSTOLE_PATIENCE: '4' }
delete env.XDG_RUNTIME_DIR
// Runs a command. Answers its exit code and its reply. `said` is called with the address that it names.
const systole = (words, said) => new Promise((done, fail) => {
  const p = spawn(path.join(home, 'bin/systole'), words, { env, cwd: home })
  let out = '', err = ''
  p.stdout.on('data', d => { out += d })
  p.stderr.on('data', d => { err += d; const url = /http:\S+/.exec(err)?.[0]; if (url && said) { said(url); said = undefined } })
  p.on('error', fail)
  p.on('close', code => { try { done({ code, ...JSON.parse(out) }) } catch { fail(new Error(`systole ${words.join(' ')} said: ${out}${err}`)) } })
})
const run = async () => (await systole(['get', 'match.run'])).data
const pause = ms => new Promise(done => setTimeout(done, ms))
// Asks again and again until the answer is good, for at most 10 seconds. Answers the last one.
const until = async (ask, good) => { let a; for (const end = Date.now() + 10000; ;) { a = await ask(); if (good(a) || Date.now() > end) return a; await pause(50) } }

async function main() {
  const browser = await chromium.launch({ args })
  let page
  const open = async (url, before) => {
    const p = await browser.newPage({ viewport: { width: 320, height: 240 } }); p.said = []
    p.on('console', m => { if (m.type() === 'error') p.said.push(m.text()) }); p.on('pageerror', e => p.said.push(String(e)))
    await before?.(p); await p.goto(url)
    return p
  }
  const box = p => p.textContent('#trouble')
  // Runs a command that wants a tab, and opens it.
  const show = async words => {
    let opened
    const reply = await systole(words, url => { opened = open(url) })
    if (opened) page = await opened
    return reply
  }

  const started = await show(['start', 'tests/trouble', '--web'])
  if (!started.ok) throw new Error(JSON.stringify(started))
  const url = started.data.url
  check('the address is only for whoever was told', /^http:\/\/localhost:\d+\/[0-9a-f]{32}\/$/.test(url), url)
  const stranger = await fetch(url.replace(/[0-9a-f]{32}/, '0'.repeat(32)))
  check('without the key there is nothing', stranger.status === 404, stranger.status)

  // The game stands still, and the tab shows it. A click so early must not count later.
  const picture = path.join(temporary, 'shot.png')
  await systole(['shot', picture])
  await page.setViewportSize({ width: 800, height: 600 })
  const differ = await until(async () => page.evaluate(differences, [fs.readFileSync(picture), await page.screenshot()].map(b => `data:image/png;base64,${b.toString('base64')}`)), n => n < 4800)
  check('the tab shows what `systole shot` draws', differ < 4800, `${differ} pixels differ`)
  // Drawing without a graphics card is slow.
  await page.setViewportSize({ width: 320, height: 240 })
  await page.keyboard.press('c')
  await pause(100)
  check('keys do nothing while the game stands still', (await run()).presses === 0)

  check('it plays', (await systole(['play'])).ok)
  await page.keyboard.press('c')
  check('a tap is one press', (await until(run, r => r.presses > 0)).presses === 1)
  await page.keyboard.down('ArrowUp')
  const a = (await until(run, r => r.presses > 1)).held, b = (await until(run, r => r.held > a)).held
  check('a key is held until it goes up', b > a, [a, b])
  await page.keyboard.up('ArrowUp')
  await pause(200)
  const c = (await run()).held
  await pause(200)
  check('and not longer', (await run()).held === c)
  await page.keyboard.type('Hi!')
  const typed = (await until(run, r => r.words.endsWith('Hi!'))).words
  check('letters are typed', typed === 'cupHi!', typed)

  await page.mouse.move(80, 60)
  await page.mouse.down()
  await page.mouse.move(160, 120)
  const dragged = await until(run, r => r.drag === 400)
  check('the mouse is where the game has it, in its own size', dragged.drag === 400, dragged)
  await page.mouse.up()
  await page.mouse.wheel(0, -240)
  const scrolled = await until(run, r => r.scrolled !== 0)
  check('the wheel scrolls', scrolled.scrolled === 1, scrolled)

  await systole(['input', 'look'])
  // Browsers give the mouse to a page only when somebody clicks.
  const isHeld = () => page.evaluate(() => document.pointerLockElement !== null)
  await pause(200)
  await page.mouse.click(160, 120)
  check('a game can hold the mouse', await until(isHeld, x => x))
  await page.mouse.move(190, 120)
  const turned = await until(run, r => r.turned > 0)
  check('then it learns how far the mouse moves', turned.turned > 0, turned)
  await systole(['pause'])
  check('a game that stands still lets go of it', !await until(isHeld, x => !x))

  await systole(['play'])
  await page.keyboard.press('F11')
  const isFull = () => page.evaluate(() => document.fullscreenElement !== null)
  check('a game can fill the screen', await until(isFull, x => x))
  await systole(['pause'])
  const file = path.join(temporary, 'run.json')
  await systole(['record', file])
  const again = await systole(['replay', file])
  check('what was played in a tab can be played again', again.data?.same === true, again)

  // A picture that a page has lost comes back, and the world is as it was.
  const before = await systole(['hash'])
  await page.reload()
  check('a page that is loaded again goes on', (await systole(['hash'])).data.hash === before.data.hash)
  check('and so does the game', (await systole(['step'])).tick === before.tick + 1)

  await systole(['input', 'hang'])
  const stuck = await systole(['step', '3'])
  check('a game that hangs is stopped', stuck.code === 4 && stuck.error.code === 'stuck' && stuck.error.message.includes(`during tick ${before.tick + 1}`), stuck)
  await systole(['input', 'hang', '--ticks', '0'])
  const free = await systole(['step'])
  check('and the session goes on without a new tab', free.ok && free.tick === before.tick + 2, free)

  // Only one tab has the game.
  const first = page
  page = await open(url)
  check('an older tab says that it is over', (await until(() => box(first), x => x)).includes('another tab'), await box(first))
  check('the new one has the game', (await systole(['step'])).tick === before.tick + 3)
  await first.close()

  await systole(['play'])
  await until(async () => (await systole(['status'])).data.state, s => s === 'playing')
  await systole(['input', 'quit'])
  check('a game can close its window', (await until(() => box(page), x => x)).includes('closed its window'), await box(page))
  await page.close()
  const gone = await until(() => systole(['step']), r => !r.ok)
  check('without a tab there is no game', gone.code === 4 && gone.error.code === 'no_tab' && gone.error.hint.includes('systole window'), gone)
  const waiting = await systole(['status'])
  check('and `status` says so', waiting.data.state === 'paused' && waiting.data.tab === false && waiting.data.url === url, waiting)
  const shown = await show(['window'])
  check('`systole window` opens the tab again', shown.ok, shown)
  const next = await systole(['step'])
  check('and the world is as it was', next.ok && next.tick === waiting.tick + 1, [waiting, next])

  // While a game plays, the session only keeps its world now and then. What came after that must not get lost with the tab.
  await systole(['play'])
  await page.keyboard.press('c')
  await until(run, r => r.presses > 2)
  await page.close()
  const cut = await systole(['status'])
  check('a tab that is closed stops the game', cut.data.state === 'paused' && cut.data.tab === false, cut)
  await show(['window'])
  const whole = await systole(['step'])
  check('nothing is lost then', whole.tick === cut.tick + 1 && (await run()).presses === 3, [cut, whole])
  await systole(['record', file])
  const twice = await systole(['replay', file])
  check('and all of it can be played again', twice.data?.same === true, twice)
  check('nothing went wrong in the tab', page.said.length === 0, page.said)

  // Pictures need WebGPU, but the game and its commands don't.
  await page.close()
  page = await open(url, p => p.addInitScript(() => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined })))
  check('a browser without WebGPU is told so', (await until(() => box(page), x => x)).includes('no WebGPU'), await box(page))
  check('and the game runs all the same', (await until(() => systole(['step']), r => r.ok)).ok)

  await systole(['stop'])
  check('the tab says when the session is over', (await until(() => box(page), x => x.startsWith('The session'))).startsWith('The session has ended'), await box(page))
  await browser.close()
}

// How many pixels differ by more than 8 in any color.
async function differences([a, b]) {
  const pixels = async url => {
    const image = new Image(); image.src = url; await image.decode()
    const flat = new OffscreenCanvas(image.width, image.height).getContext('2d'); flat.drawImage(image, 0, 0)
    return flat.getImageData(0, 0, image.width, image.height)
  }
  const [x, y] = [await pixels(a), await pixels(b)]
  if (x.width !== y.width || x.height !== y.height) return Infinity
  let n = 0
  for (let i = 0; i < x.data.length; i += 4) if ([0, 1, 2].some(c => Math.abs(x.data[i + c] - y.data[i + c]) > 8)) n++
  return n
}

main().catch(e => { wrong++; console.log(e) }).finally(async () => {
  await systole(['stop', '--session', 'trouble']).catch(() => {})
  fs.rmSync(temporary, { recursive: true, force: true })
  console.log(`tab: ${checks} checks, ${wrong} wrong`)
  process.exit(wrong ? 1 : 0)
})
