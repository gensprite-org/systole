#!/usr/bin/env node
// Does what a player does with the tab of `systole start --web`: keys, mouse, closing it, opening it twice, and listening.
// Needs bin/systole, `blood` on the PATH, and Playwright with its Chromium. Run from anywhere: node tests/tab.cjs
// or only a part of it, which is `playing`, `stretching`, `looking`, `shading`, `making` or `hearing`: node tests/tab.cjs looking
// What commands do with a game in a tab is tested with `node tests/in-tabs.cjs tests/commands.sh coins`, and so on.
const { launch, holdsMouse, record, differences, print, settled } = require('./launch.cjs')
const { spawn } = require('child_process')
const fs = require('fs'), os = require('os'), path = require('path')

const home = path.join(__dirname, '..')
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'systole-tab-'))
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
const until = async (ask, good, seconds = 10) => { let a; for (const end = Date.now() + seconds * 1000; ;) { a = await ask(); if (good(a) || Date.now() > end) return a; await pause(50) } }

async function main() {
  // Otherwise a browser without a window plays sounds at once, unlike those that people have.
  const browser = await launch(['--autoplay-policy=document-user-activation-required'])
  let page
  const open = async (url, before) => {
    const p = await browser.newPage({ viewport: { width: 320, height: 240 } }); p.said = []
    p.on('console', m => { if (m.type() === 'error') p.said.push(m.text()) }); p.on('pageerror', e => p.said.push(String(e)))
    await before?.(p); await p.goto(url)
    return p
  }
  const box = p => p.textContent('#trouble')
  // Waits until the session knows what was done in the tab, and the tab shows what came of it. On a slow computer that takes longer than
  // any fixed time: one request may be on its way already, the next one tells, and the one after that comes when the answer is shown.
  const settle = async () => { await pause(200); for (let i = 0; i < 3; i++) await page.waitForResponse('**/beat') }
  // Runs a command that wants a tab, and opens it.
  const show = async words => {
    let opened
    const reply = await systole(words, url => { opened = open(url) })
    if (opened) page = await opened
    return reply
  }

  const parts = { playing, stretching, looking, shading, making, hearing }
  for (const name of process.argv.length > 2 ? process.argv.slice(2) : Object.keys(parts)) { await parts[name](); await page.close() }
  await browser.close()

  // How many pixels in the tab differ from those in a file.
  async function differ(picture) { return page.evaluate(differences, [fs.readFileSync(picture), await page.screenshot()].map(b => `data:image/png;base64,${b.toString('base64')}`)) }

  // Whether the tab shows what `systole shot` draws, but for one pixel in a hundred.
  async function looksRight(what, width, height) {
    const picture = path.join(temporary, 'shot.png'), most = width * height / 100
    await systole(['shot', picture])
    await page.setViewportSize({ width, height })
    // Without a graphics card it takes a while until everything is there for the first picture.
    const n = await until(() => differ(picture), n => n < most, 30)
    check(what, n < most, `${n} pixels differ`)
    if (n >= most) for (const [who, bytes] of [['The tab', await page.screenshot()], ['It should be', fs.readFileSync(picture)]]) await print(page, who, `data:image/png;base64,${bytes.toString('base64')}`)
  }

  async function playing() {
    const started = await show(['start', 'tests/trouble', '--web'])
    if (!started.ok) throw new Error(JSON.stringify(started))
    const url = started.data.url
    check('the address is only for whoever was told', /^http:\/\/localhost:\d+\/[0-9a-f]{32}\/$/.test(url), url)
    const stranger = await fetch(url.replace(/[0-9a-f]{32}/, '0'.repeat(32)))
    check('without the key there is nothing', stranger.status === 404, stranger.status)

    // The game stands still, and the tab shows it. A click so early must not count later.
    await looksRight('the tab shows what `systole shot` draws', 800, 600)
    // Drawing without a graphics card is slow.
    await page.setViewportSize({ width: 320, height: 240 })
    await page.keyboard.press('c')
    await settle()
    check('keys do nothing while the game stands still', (await run()).presses === 0)

    check('it plays', (await systole(['play'])).ok)
    await page.keyboard.press('c')
    check('a tap is one press', (await until(run, r => r.presses > 0)).presses === 1)
    await page.keyboard.down('ArrowUp')
    const a = (await until(run, r => r.presses > 1)).held, b = (await until(run, r => r.held > a)).held
    check('a key is held until it goes up', b > a, [a, b])
    await page.keyboard.up('ArrowUp')
    await settle()
    const c = (await run()).held
    await pause(200)
    check('and not longer', (await run()).held === c)
    // A gamepad, which this browser doesn't have.
    const holdPad = (a, x) => page.evaluate(([a, x]) => { navigator.getGamepads = () => [null, { connected: true, mapping: 'standard', buttons: Array.from({ length: 17 }, (_, i) => ({ value: i ? 0 : a })), axes: [x, 0, 0, 0] }] }, [a, x])
    const sofar = (await run()).presses
    await holdPad(1, 0)
    check('a button of a gamepad is a press', (await until(run, r => r.presses > sofar)).presses === sofar + 1)
    await holdPad(0, 0.9)
    check('and so is a stick', (await until(run, r => r.presses > sofar + 1)).presses === sofar + 2)
    await holdPad(0, 0)
    await settle()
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

    const holds = await holdsMouse(browser)
    if (holds !== 'nothing') {
      await systole(['input', 'look'])
      // Browsers give the mouse to a page only when somebody clicks.
      const isHeld = () => page.evaluate(() => document.pointerLockElement !== null)
      await settle()
      await page.mouse.click(160, 120)
      check('a game can hold the mouse', await until(isHeld, x => x))
      const before = await settled(async () => (await run()).turned)
      if (holds === 'moves') await page.mouse.move(190, 120)
      else {
        console.log(`This browser tells pages wrong movements: ${holds}. So the test tells the tab itself.`)
        await page.evaluate(() => document.querySelector('canvas').dispatchEvent(new PointerEvent('pointermove', { movementX: 30, bubbles: true })))
      }
      // The game is 800 pixels wide, and the tab 320.
      const turned = (await until(run, r => r.turned !== before)).turned - before
      check('then it learns how far the mouse moves', turned === 75, turned)
      await systole(['pause'])
      check('a game that stands still lets go of it', !await until(isHeld, x => !x))
    } else console.log('This browser never lets a page hold the mouse, so that is not tested here.')

    await systole(['play'])
    await page.keyboard.press('F11')
    const isFull = () => page.evaluate(() => document.fullscreenElement !== null)
    check('a game can fill the screen', await until(isFull, x => x))
    await systole(['pause'])
    const file = path.join(temporary, 'run.json')
    await systole(['record', file])
    const again = await systole(['replay', file])
    check('what was played in a tab can be played again', again.data?.same === true, again)

    // Browsers sometimes fail to send a long text, or lose the answer. Here both happen to each question of the game.
    const tries = new Map(), start = await systole(['hash'])
    await page.route('**/game/*/*', async route => {
      const url = route.request().url(), n = (tries.get(url) ?? 0) + 1
      tries.set(url, n)
      if (n > 2) return route.continue()
      if (n === 2) await route.fetch().catch(() => {})
      await route.abort().catch(() => {})
    })
    const steps = []
    for (let i = 0; i < 3; i++) steps.push((await systole(['step'])).tick - start.tick)
    check('nothing is lost or heard twice when a browser fails to send', steps.join() === '1,2,3' && [...tries.values()].some(n => n > 2), [steps, [...tries]])
    await systole(['record', file])
    const resent = await systole(['replay', file])
    check('and what was played then can be played again', resent.data?.same === true, resent)
    await page.unroute('**/game/*/*')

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
    await until(run, r => r.presses > 4)
    await page.close()
    const cut = await systole(['status'])
    check('a tab that is closed stops the game', cut.data.state === 'paused' && cut.data.tab === false, cut)
    await show(['window'])
    const whole = await systole(['step'])
    check('nothing is lost then', whole.tick === cut.tick + 1 && (await run()).presses === 5, [cut, whole, await run()])
    await systole(['record', file])
    const twice = await systole(['replay', file])
    check('and all of it can be played again', twice.data?.same === true, twice)
    check('nothing went wrong in the tab', page.said.length === 0, page.said)
    const printed = page.waitForEvent('console', { predicate: m => m.text().includes('about to crash'), timeout: 10000 }).then(m => m.text(), String)
    await systole(['input', 'crash']); await systole(['step']); await systole(['input', 'crash', '--ticks', '0'])
    check('what `dbg` prints is in the console', (await printed) === 'systole/tests/trouble/src/trouble.blood:22: about to crash', await printed)
    check('without sounds nobody has to click', !await page.isVisible('#hint'))

    // Pictures need WebGPU, but the game and its commands don't.
    await page.close()
    page = await open(url, p => p.addInitScript(() => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined })))
    check('a browser without WebGPU is told so', (await until(() => box(page), x => x)).includes('no WebGPU'), await box(page))
    check('and the game runs all the same', (await until(() => systole(['step']), r => r.ok)).ok)

    await systole(['stop'])
    check('the tab says when the session is over', (await until(() => box(page), x => x.startsWith('The session'))).startsWith('The session has ended'), await box(page))
  }

  // Files for pictures: models of both kinds, and light that was followed through a scene.
  // A project that may show more does so in a tab of another shape.
  async function stretching() {
    const menu = await show(['start', 'tests/menu', '--web'])
    check('a menu starts', menu.ok, menu)
    const wide = path.join(home, 'tests/menu/wide.png')
    await page.setViewportSize({ width: 1800, height: 720 })
    const n = await until(() => differ(wide), n => n < 1800 * 720 / 100, 30)
    check('a wide tab shows more', n < 1800 * 720 / 100, `${n} pixels differ`)
    await page.setViewportSize({ width: 450, height: 180 })
    await systole(['play'])
    await page.mouse.click(242, 8)
    const at = await until(async () => (await systole(['get', 'data.menu.page'])).data, p => p === 'shop')
    check('a click finds the button where it is shown', at === 'shop', at)
    check('nothing went wrong in the wide tab', page.said.length === 0, page.said)
    await systole(['stop'])
  }

  async function looking() {
    const models = await show(['start', 'tests/models', '--web'])
    check('a game with models starts', models.ok && models.data.warnings.length === 0, models)
    await looksRight('the tab shows models', 960, 540)
    // Now only one picture comes, because the game stands still and no command follows. A model and the ground share a file.
    await page.reload()
    const again = await until(() => differ(path.join(temporary, 'shot.png')), n => n < 960 * 540 / 100, 30)
    check('and all of them when it is loaded again', again < 960 * 540 / 100, `${again} pixels differ`)
    check('nothing went wrong in the tab with models', page.said.length === 0, page.said)
    await systole(['stop'])
    await page.close()

    const sparks = await show(['start', 'tests/particles', '--web'])
    check('a game with particles starts', sparks.ok && sparks.data.warnings.length === 0, sparks)
    for (const what of [['step', '150'], ['input', 'pop'], ['input', 'shoot'], ['step', '14']]) await systole(what)
    await looksRight('the tab shows the same particles', 960, 540)
    check('nothing went wrong in the tab with particles', page.said.length === 0, page.said)
    await systole(['stop'])
    await page.close()

    await show(['start', 'tests/forest', '--web'])
    // The edges of so many leaves differ between two drivers, but not in the same browser. So copies are compared with entities there. In
    // between there is something else, or nobody could tell whether the second picture has come.
    await systole(['load', 'scenes/windy-entities.json'])
    await looksRight('the tab shows some plants', 960, 540)
    const entities = path.join(temporary, 'entities.png')
    fs.writeFileSync(entities, await page.screenshot())
    await systole(['load', 'scenes/between.json'])
    const other = await until(() => differ(entities), n => n > 960 * 540 / 10, 30)
    check('and other ones', other > 960 * 540 / 10, `${other} pixels differ`)
    await systole(['load', 'scenes/windy-copies.json'])
    const same = await until(() => differ(entities), n => n < 960 * 540 / 10000, 30)
    check('copies look the same as entities, also in the wind', same < 960 * 540 / 10000, `${same} pixels differ`)
    // The game in its worker has read their file as well.
    await systole(['load', 'scenes/few.json'])
    await systole(['step'])
    const near = await systole(['get', 'ranger.nearby.kinds'])
    check('and the game knows where they are', String(near.data) === '2,3,16', near)
    check('nothing went wrong in the tab with copies', page.said.length === 0, page.said)
    await systole(['stop'])
    await page.close()

    await show(['start', 'tests/looks', '--web'])
    const light = path.join(home, 'tests/looks/assets/lit-by-a-tab.light')
    try {
      const { width, height } = JSON.parse(fs.readFileSync(path.join(home, 'tests/looks/project.json')))
      await systole(['patch', 'ball', JSON.stringify({ tones: { curve: 'camera' }, bounced: { file: path.basename(light), size: { x: 12, y: 8, z: 12 }, step: 1 } })])
      const dark = path.join(temporary, 'dark.png')
      await systole(['shot', dark])
      const baked = await systole(['bake', '--rays', '64'])
      check('light can be followed through a scene', baked.ok, baked)
      // Until then there was no such file.
      page.said.length = 0
      await systole(['reload'])
      await looksRight('and the tab shows it', width, height)
      const n = await differ(dark)
      check('which is more than without it', n > width * height / 20, `${n} pixels differ`)
      check('nothing went wrong in the tab with light', page.said.length === 0, page.said)
      await systole(['stop'])
    } finally { fs.rmSync(light, { force: true }) }
  }

  // What a page plays, as in tests/hearing.py: a hum that loops, 440 on the left and 660 on the right, and a beep.
  // Shaders that the game wrote, and one that is changed while the tab is open. In a copy, because of that.
  async function shading() {
    const copy = path.join(temporary, 'shading'), game = path.join(copy, 'tests/materials')
    for (const part of ['pkg/systole', 'pkg/box', 'pkg/bbox3d', 'tests/materials']) fs.cpSync(path.join(home, part), path.join(copy, part), { recursive: true })
    fs.writeFileSync(path.join(copy, 'workspace.blood'), 'Workspace { members: ["pkg/*", "tests/*"] }\n')
    const started = await show(['start', game, '--web'])
    check('a game with shaders starts', started.ok, started)
    await systole(['input', 'go']); await systole(['step', '20'])
    await looksRight('the tab shows the shaders of a game', 960, 540)
    await systole(['load', 'scenes/all.json']); await systole(['step', '70'])
    await looksRight('also those of particles, words, and what is drawn in code', 960, 540)
    await systole(['load', 'scenes/shaders.json']); await systole(['step', '20'])
    const file = path.join(game, 'assets/materials/toon.wgsl'), first = fs.readFileSync(file, 'utf8')
    fs.writeFileSync(file, first.replace('paint.rgb', 'paint.bgr'))
    const reloaded = await systole(['reload'])
    check('a changed shader is read again', reloaded.ok, reloaded)
    await looksRight('the tab shows the changed shader', 960, 540)
    fs.writeFileSync(file, first.replace('paint.rgb', 'paint.rgbb.x'))
    const refused = await systole(['reload'])
    check('a shader with a mistake is refused', refused.error?.problems?.[0].code === 'bad_material', refused)
    // `systole shot` reads the files each time, so it would show that one in pink. The tab keeps what it has.
    await pause(1000)
    const kept = await differ(path.join(temporary, 'shot.png'))
    check('the tab goes on showing the one before', kept < 960 * 540 / 100, `${kept} pixels differ`)
    check('nothing went wrong in the tab with shaders', page.said.length === 0 && await box(page) === '', [page.said, await box(page)])
    await systole(['stop'])
  }

  async function making() {
    // Meshes that the game makes come only once, and those that it doesn't use anymore are let go of.
    const made = await show(['start', 'tests/made', '--web'])
    check('a game that makes meshes starts', made.ok, made)
    await looksRight('the tab shows meshes that the game has made', 960, 540)
    await systole(['patch', 'maker', '{"meshes":{"blocks":3}}'])
    await looksRight('it shows another one after a change', 960, 540)
    const from = (await systole(['play'])).tick
    const later = await until(async () => (await systole(['status'])).tick, tick => tick > from + 240, 60)
    check('time goes by in the tab with meshes', later > from + 240, later)
    await systole(['pause'])
    await systole(['patch', 'maker', '{"meshes":{"blocks":6}}'])
    await looksRight('and the first one again, long after it was let go of', 960, 540)
    check('nothing went wrong in the tab with meshes', page.said.length === 0, page.said)
    await systole(['stop'])
  }

  async function hearing() {
    let opened
    const reply = await systole(['start', 'tests/sounds', '--web'], url => { opened = open(url, p => p.addInitScript(record)) })
    page = await opened
    check('a game with sounds starts', reply.ok, reply)
    const heard = async () => (await page.evaluate(() => window.heard ?? [[], []])).map(side => Float32Array.from(side))
    const hint = () => page.isVisible('#hint')
    await systole(['play'])
    // Playwright counts as somebody who clicks when it looks into a page, so it must not do so before there is a sound.
    await pause(1000)
    check('browsers want a click first', await until(hint, x => x))
    await page.mouse.click(100, 100)
    check('and then no more', !await until(hint, x => !x))
    await pause(1500)
    await page.keyboard.press('b')
    await pause(600)
    await page.keyboard.press('k')
    await pause(700)
    await systole(['pause'])
    // The tab hears of it a little later, and on a busy computer that takes longer. The page itself looks at the last tenth of a
    // second: handing out all that was heard would keep it busy.
    await until(() => page.evaluate(() => window.heard[0].slice(-4800).every(x => Math.abs(x) < 0.001)), x => x)
    const [left, right] = await heard(), rate = 48000, step = rate / 20
    // How much of a tone there is in each twentieth of a second.
    const strength = (side, tone) => Array.from({ length: Math.floor(side.length / step) }, (_, k) => {
      let [a, b] = [0, 0]
      for (let i = 0; i < step; i++) { const x = side[k * step + i], t = 2 * Math.PI * tone * i / rate; a += x * Math.cos(t); b += x * Math.sin(t) }
      return 2 / step * Math.hypot(a, b)
    })
    const [low, high] = [strength(left, 440), strength(right, 660)]
    const hum = low.map((x, i) => x > 0.1 ? i : -1).filter(i => i >= 0), beep = strength(left, 2000).filter(x => x > 0.02)
    check('the hum goes on for longer than its file lasts', hum.length > 34 && hum.at(-1) - hum[0] < hum.length + 2, hum)
    const inside = hum.slice(2, -2), mean = list => inside.reduce((n, i) => n + list[i], 0) / inside.length
    check('each side has its own tone', mean(high) > 0.15 && mean(strength(left, 660)) < 0.03 && mean(strength(right, 440)) < 0.03, [mean(high), mean(strength(left, 660)), mean(strength(right, 440))])
    check('the beep is short, and twice as high as its file', beep.length >= 4 && beep.length <= 15, beep)
    const knock = [strength(left, 3000), strength(right, 3000)], loud = knock[1].map((x, i) => x > 0.05 ? i : -1).filter(i => i >= 0)
    check('what is on the right is heard there, and a little on the left', loud.length > 0 && loud.every(i => knock[0][i] < knock[1][i] * 0.35), knock)
    check('and then it is silent again', left.slice(-rate / 10).every(x => Math.abs(x) < 0.001))
    check('nothing went wrong in the tab with sounds', page.said.length === 0, page.said)
    await systole(['stop'])
  }
}

main().catch(e => { wrong++; console.log(e) }).finally(async () => {
  for (const name of ['trouble', 'models', 'particles', 'made', 'looks', 'sounds']) await systole(['stop', '--session', name]).catch(() => {})
  fs.rmSync(temporary, { recursive: true, force: true })
  console.log(`tab: ${checks} checks, ${wrong} wrong`)
  process.exit(wrong ? 1 : 0)
})
