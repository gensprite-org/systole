#!/usr/bin/env node
// Plays exported pages in a real browser: the coin game, one that is told what a player does, one that ends by itself, and one with
// models, one in which the player chooses the keys, and one that several play in a room. Pictures are compared with those of the native build.
// Needs bin/systole, `blood` on the PATH, and Playwright with its Chromium. Run from anywhere: node tests/browser.cjs
// or only a part of it, which is `coins`, `trouble`, `exported`, `stretched`, `courtyard`, `forest`, `materials`, `keys` or `rooms`: node tests/browser.cjs coins
const { launch, holdsMouse, record, differences, print, settled } = require('./launch.cjs')
const { spawn } = require('child_process')
const fs = require('fs'), os = require('os'), path = require('path')

const home = path.join(__dirname, '..')
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'systole-browser-'))
let checks = 0, wrong = 0
const check = (what, good, seen) => { checks++; if (!good) { wrong++; console.log(`WRONG: ${what}${seen === undefined ? '' : `: ${typeof seen === 'string' ? seen : JSON.stringify(seen)}`.slice(0, 600)}`) } }
const SMALL = { width: 320, height: 180 }

// Takes the place of the browser's own calls for each picture, so that a test decides how much time passes.
function holdTime() {
  const waiting = []
  let now = 0
  window.requestAnimationFrame = f => waiting.push(f)
  window.isReady = () => waiting.length > 0 || !document.querySelector('#trouble').hidden
  // The first call only draws. Each one after it is one tick.
  window.pass = n => { for (let i = 0; i < n; i++) { now += 1000 / 60; for (const f of waiting.splice(0)) f(now) } }
  window.picture = () => { window.pass0(); return document.querySelector('canvas').toDataURL() }
  // Draws again without a tick, if the canvas has a new size.
  window.pass0 = () => { for (const f of waiting.splice(0)) f(now) }
  // No real time passes in between, in which a picture could get done. So each one is at once, unless a test collects them in `undone`.
  GPUQueue.prototype.onSubmittedWorkDone = () => window.undone ? new Promise(done => undone.push(done)) : { then: done => done() }
}

const servers = []
process.on('exit', () => servers.forEach(s => s.kill()))

// Exports a game. Answers where a server has its page, which runs until the tests are over.
async function exported(game) {
  const systole = spawn(path.join(home, 'bin/systole'), ['export', path.join(home, game), '--web', '--serve', '--to', temporary], { stdio: ['ignore', 'pipe', 'inherit'] })
  servers.push(systole)
  const line = await new Promise((done, fail) => {
    let said = ''
    systole.stdout.on('data', data => { said += data; if (said.includes('\n')) done(said) })
    systole.on('error', fail); systole.on('close', () => fail(new Error(`systole export said: ${said}`)))
  })
  const { url, warnings } = JSON.parse(line).data ?? {}
  if (!url) throw new Error(`systole export said: ${line}`)
  check(`${game} is exported without warnings`, warnings === undefined, warnings)
  return url
}

async function main() {
  const browser = await launch()
  const trouble = page => page.textContent('#trouble')
  // Opens a page in which time stands still. `said` are its mistakes, and `told` is what the game logs.
  const listen = page => {
    page.said = []; page.told = []
    // Chromium on Windows sometimes has no room for one more connection. The page asks again, and says so itself if that doesn't help.
    page.on('console', m => { if (m.type() === 'error' && !m.text().includes('net::ERR_NO_BUFFER_SPACE')) page.said.push(m.text()); if (m.type() === 'log') page.told.push(m.text()) })
    page.on('pageerror', e => page.said.push(String(e)))
    return page
  }
  const go = async (page, address) => { await page.goto(address); await page.waitForFunction(() => isReady(), null, { polling: 50 }) }
  const open = async (address, before, context = browser) => {
    const page = listen(await context.newPage()); await page.setViewportSize(SMALL)
    await page.addInitScript(holdTime); await before?.(page)
    await go(page, address)
    return page
  }
  const pass = (page, n) => page.evaluate(n => pass(n), n)
  // Whether the page shows the same as a picture of the native build, but for one pixel in a hundred, or so many. Ticks run while the picture is
  // small, because drawing without a graphics card is slow.
  const looksLike = async (page, file, [width, height] = [1280, 720], most = 1) => {
    await page.setViewportSize({ width, height })
    const drawn = await page.evaluate(() => picture())
    const saved = fs.readFileSync(path.join(home, file))
    const n = await page.evaluate(differences, [drawn, `data:image/png;base64,${saved.toString('base64')}`])
    check(`the picture is like ${file}`, n * 100 <= width * height * most, `${n} pixels differ`)
    if (n * 100 > width * height * most) await print(page, 'The page', drawn)
    await page.setViewportSize(SMALL)
  }

  async function coins() {
    const address = await exported('demos/coins')
    // The slower a graphics card is, the fewer pictures wait for it, but the game goes on meanwhile: the player falls. The clock is the
    // test's own. This comes after the other pages, because all that is drawn here keeps them waiting.
    const slowly = async () => {
      const page = await open(address)
      const before = await page.evaluate(() => {
        window.drawn = 0; window.clock = 0; performance.now = () => clock
        const next = GPUCanvasContext.prototype.getCurrentTexture
        GPUCanvasContext.prototype.getCurrentTexture = function () { drawn++; return next.call(this) }
        // Draws one picture that takes so long. Answers how many are drawn in the ten ticks after it.
        window.after = async took => {
          window.undone = []; pass(1); clock += took
          undone.splice(0).forEach(done => done()); await undefined
          drawn = 0; pass(10); return drawn
        }
        return picture()
      })
      const counts = []
      for (const took of [5, 30, 80]) { counts.push(await page.evaluate(took => after(took), took)); await page.evaluate(async () => { clock += 1000; undone.splice(0).forEach(done => done()); await undefined }) }
      check('a slower graphics card gets fewer pictures at once', counts.join() === '10,2,1', counts)
      const moved = await page.evaluate(differences, [before, await page.evaluate(() => picture())])
      check('the next one shows what has happened since', moved > 1000, moved)
      check('nothing went wrong', page.said.length === 0, page.said)
      await page.close()
    }
    const plays = async () => {
      const page = await open(address)
      await pass(page, 1)
      await looksLike(page, 'demos/coins/checks/start.png')
      await page.keyboard.down('ArrowRight')
      await pass(page, 60)
      // The other key for the same action, on a keyboard with Cyrillic letters. One of the two is enough to go on walking.
      await page.evaluate(() => dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyD', key: 'в' })))
      await page.keyboard.up('ArrowRight')
      await pass(page, 53)
      await looksLike(page, 'demos/coins/checks/three-coins.png')
      check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', page.said)
      await page.close()
    }

    const letsGo = async () => {
      const page = await open(address)
      const change = () => page.evaluate(() => { const before = picture(); pass(10); return [before, picture()] }).then(two => page.evaluate(differences, two))
      // The player falls from 3 m first. After that, only the edges of the coins move by themselves.
      await pass(page, 61)
      const still = await change()
      check('nothing much moves before a key is pressed', still < 100, `${still} pixels changed`)
      await page.keyboard.down('ArrowRight')
      const walking = await change()
      check('the player walks', walking > 1000, `${walking} pixels changed`)
      await page.evaluate(() => { dispatchEvent(new Event('blur')); pass(2) })
      const stopped = await change()
      check('the player stops when the window has no keyboard any more', stopped < 100, `${stopped} pixels changed`)
      // A screen that is faster than the ticks asks for pictures when nothing has changed. Then the last one has to stay.
      const [one, two] = await page.evaluate(() => { pass(1); const kept = document.querySelector('canvas').toDataURL(); return [kept, picture()] })
      check('a picture without a tick is the last one', one === two)
      check('nothing went wrong', page.said.length === 0, page.said)
      await page.close()
    }

    // Each file gets lost the first time.
    const loses = async () => {
      const lost = new Set()
      const page = await open(address, page => page.route('**/*.{json,wasm,glb,png,ttf,wav,ogg}', route => { const url = route.request().url(); if (lost.has(url)) return route.continue(); lost.add(url); return route.abort('failed') }))
      check('files that get lost on their way are asked for again', lost.size > 2 && await trouble(page) === '', [[...lost], await trouble(page)])
      await pass(page, 1)
      await looksLike(page, 'demos/coins/checks/start.png')
      await page.close()
    }

    const says = async (what, before, words) => {
      const page = await open(address, before), text = await trouble(page)
      check(what, words.every(w => text.includes(w)), text)
      await page.close()
    }

    await Promise.all([
      plays(), letsGo(), loses(),
      says('a browser without WebGPU is told so', page => page.addInitScript(() => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined })), ['no WebGPU']),
      says('a file that is missing is named', page => page.route('**/scenes/main.json', route => route.fulfill({ status: 404 })), ['scenes/main.json', '404']),
      says('a file that never comes is named', page => page.route('**/scenes/main.json', route => route.abort('failed')), ['scenes/main.json could not be loaded']),
      says('a scene with a mistake is named', page => page.route('**/scenes/main.json', route => route.fulfill({ body: '{ "entities": [{ "id": "a", "colour": 1 }] }' })), ['`version` is required', 'no field `colour`']),
    ])
    await slowly()
  }

  // What a player does. The game tells what it knows of that when `t` is pressed.
  async function troubled() {
    const address = await exported('tests/trouble')
    const player = await browser.newContext(), page = await open(address, undefined, player)
    const tap = async key => { await page.keyboard.press(key); await pass(page, 2) }
    const last = words => page.told.findLast(t => t.includes(words)) ?? ''
    const run = async () => { await tap('t'); return JSON.parse(/\{.*/.exec(last('"level"'))?.[0] ?? '{}') }
    await pass(page, 1)
    await page.keyboard.press('c')
    await pass(page, 2)
    check('a tap between two ticks is one press', (await run()).presses === 1)
    await page.keyboard.down('ArrowUp')
    const before = (await run()).held
    await pass(page, 10)
    const after = (await run()).held
    check('a key is held until it goes up', after - before === 12, [before, after])
    await page.keyboard.up('ArrowUp')
    const pad = a => page.evaluate(a => { navigator.getGamepads = () => [{ connected: true, mapping: 'standard', buttons: Array.from({ length: 17 }, (_, i) => ({ value: i ? 0 : a })), axes: [0, 0, 0, 0] }] }, a)
    await pass(page, 1)
    await pad(1); await pass(page, 2); await pad(0); await pass(page, 2)
    check('a button of a gamepad is a press', (await run()).presses === 3, await run())
    await page.keyboard.type('Hi!')
    const typed = (await run()).words
    check('letters are typed', typed === 'ctupttttHi!t', typed)

    // The game is 800 by 600 pixels, and the page has room for 240 by 180 of them in its middle.
    await page.mouse.move(100, 60)
    await page.mouse.down()
    await page.mouse.move(160, 90)
    await page.mouse.wheel(0, -240)
    await page.waitForTimeout(100)
    const dragged = await run()
    check('the mouse is where the game has it, in its own size', Math.abs(dragged.drag - 400) < 1e-6, dragged)
    check('the wheel scrolls', dragged.scrolled !== 0, dragged)
    await page.mouse.up()

    // The browser takes a moment for both. While another part of this test draws without a graphics card, that can be more than 5 seconds.
    const comes = what => page.waitForFunction(what, null, { polling: 50, timeout: 60000 }).then(() => true, () => false)
    const isHeld = () => page.evaluate(() => document.pointerLockElement !== null)
    const holds = await holdsMouse(browser)
    if (holds !== 'nothing') {
      await tap('l')
      check('nobody holds the mouse without a click', !await isHeld())
      await page.mouse.click(160, 90)
      check('a game can hold the mouse', await comes(() => document.pointerLockElement !== null))
      const turned = await settled(async () => (await run()).turned)
      if (holds === 'moves') { await page.mouse.move(190, 90); await page.waitForTimeout(100) }
      else {
        console.log(`This browser tells pages wrong movements: ${holds}. So the test tells the page itself.`)
        await page.evaluate(() => document.querySelector('canvas').dispatchEvent(new PointerEvent('pointermove', { movementX: 30, bubbles: true })))
      }
      const by = (await run()).turned - turned
      check('then it learns how far the mouse moves', Math.abs(by - 100) < 1e-6, by)
    } else console.log('This browser never lets a page hold the mouse, so that is not tested here.')

    await tap('n')
    await pass(page, 2)
    check('a game can save its files', last('saved: ').includes('data/notes.json'), page.told)
    check('but not a scene with mistakes', last('refused: ').includes('scenes/notes.json'), page.told)
    await tap('r')
    await pass(page, 2)
    check('and open them', /opened: .*"value":3\b/.test(last('opened: ')), last('opened: '))
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])

    await tap('F11')
    // Without the game's wish, this key would be the browser's own, and it does nothing in a browser without a window.
    check('a game can fill the screen', await comes(() => document.fullscreenElement !== null))
    await tap('q')
    check('a game can close its window', (await trouble(page)).includes('Load the page again') && !await isHeld(), await trouble(page))

    page.told.length = 0
    await go(page, address)
    await pass(page, 1)
    await tap('r')
    await pass(page, 2)
    check('what it saved is there on the next visit', /opened: .*"value":3\b/.test(last('opened: ')), page.told)
    // Another export may have other files.
    await page.route('**/game.json', async route => { const a = await (await route.fetch()).json(); await route.fulfill({ json: { ...a, build: 'newer' } }) })
    page.told.length = 0
    await go(page, address)
    await pass(page, 1)
    await tap('r')
    await pass(page, 2)
    check('but not in another export', last('refused: ').includes('no such file'), page.told)
    check('and nothing of it stays', await page.evaluate(() => Object.keys(localStorage).every(k => !k.includes('/files/'))))

    await tap('x')
    check('a crash is told', await trouble(page) === 'The game crashed in trouble.tick.', await trouble(page))
    check('and the console says why', page.said.at(-1) === 'blood trap: bounds_check in trouble.tick', page.said)

    // The engine stops this one itself, because the game asks for something that isn't there.
    await go(page, address)
    await pass(page, 1)
    await tap('w')
    check('what the engine has to say is told', (await trouble(page)).startsWith('The game stopped: `w.only("rnu")` found nothing'), await trouble(page))
    await player.close()
  }

  // The first visit ends by itself, and the second one crashes. See tests/exporting.py, which plays the same outside of a browser.
  async function twice() {
    const address = await exported('tests/exported')
    const player = await browser.newContext(), page = await open(address, p => p.addInitScript(record), player)
    const saves = () => page.evaluate(() => Object.fromEntries(Object.entries(localStorage).map(([k, v]) => [decodeURIComponent(k), v])))
    await pass(page, 41)
    const heard = await page.waitForFunction(() => heard[0].some(x => Math.abs(x) > 0.05), null, { polling: 100, timeout: 20000 }).then(() => true, () => false)
    check('it is heard', heard)
    check('without a click nobody is asked for one when it is heard already', !await page.isVisible('#hint'))
    await pass(page, 30)
    const now = await saves(), names = Object.keys(now)
    check('it remembers for its player', now['systole/Salz & Übung: the test/saves/runs'] === '1', now)
    check('it goes to other scenes and reads its files', now['systole/Salz & Übung: the test/saves/words']?.includes('from a file'), now)
    check('it keeps nothing else', names.length === 2, names)
    check('the first visit ends by itself', (await trouble(page)).includes('The game is over'), await trouble(page))
    await page.waitForTimeout(300)
    const length = () => page.evaluate(() => heard[0].length), a = await length()
    await page.waitForTimeout(300)
    check('and is silent then', await length() === a)
    check('nothing went wrong', page.said.length === 0, page.said)

    await go(page, address)
    await pass(page, 40)
    check('the second visit remembers the first', (await saves())['systole/Salz & Übung: the test/saves/runs'] === '2', await saves())
    check('what the game logs is in the console', page.told.some(t => t.endsWith('this is run 2')), page.told)
    check('a crash is told', await trouble(page) === 'The game crashed in exported.tick.', await trouble(page))
    await player.close()

    // Some browsers keep nothing. The game goes on for as long as the page is open.
    const other = await open(address, p => p.addInitScript(() => Object.defineProperty(window, 'localStorage', { get() { throw new Error('not here') } })))
    await pass(other, 71)
    check('a browser that keeps nothing plays all the same', (await trouble(other)).includes('The game is over'), await trouble(other))
    await other.close()
  }

  // Models of three kinds, with their pictures, and all of the light.
  // A project that may show more does so in a page of another shape.
  async function stretched() {
    const page = await open(await exported('tests/menu'))
    await pass(page, 1)
    await looksLike(page, 'tests/menu/wide.png', [1800, 720])
    await looksLike(page, 'tests/menu/settings.png')
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', page.said)
    await page.close()
  }

  async function courtyard() {
    const address = await exported('demos/courtyard')
    const page = await open(address)
    await pass(page, 1)
    await looksLike(page, 'demos/courtyard/checks/evening.png')
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])
    await page.close()
  }

  // Ten thousand copies, whose places and models the page finds in a file. So many leaves have edges everywhere, which drivers smooth differently.
  async function forest() {
    const page = await open(await exported('tests/forest'))
    await pass(page, 1)
    await looksLike(page, 'tests/forest/checks/many.png', [960, 540], 4)
    check('nothing went wrong in the forest', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])
    await page.close()
  }

  // Shaders that the game wrote. A browser is stricter with them than the native build. They are in a scene that the game goes to later,
  // so their files and pictures arrive while it runs.
  async function materials() {
    const address = await exported('tests/materials')
    const page = await open(address)
    await pass(page, 1)
    await page.keyboard.down('KeyO'); await pass(page, 1); await page.keyboard.up('KeyO')
    await settled(() => page.evaluate(() => picture()))
    await looksLike(page, 'tests/materials/checks/start.png', [960, 540])
    await page.keyboard.down('KeyD'); await pass(page, 1); await page.keyboard.up('KeyD')
    await looksLike(page, 'tests/materials/checks/dyed.png', [960, 540])
    // Particles, words, and what the game draws in code.
    await page.keyboard.down('KeyP'); await pass(page, 1); await page.keyboard.up('KeyP')
    await settled(() => page.evaluate(() => picture()))
    // As many ticks as in `tests/commands.sh`.
    await pass(page, 70)
    await looksLike(page, 'tests/materials/checks/all.png', [960, 540])
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])
    await page.close()
  }

  // A page has to read the triangles for its colliders out of the models by itself.
  async function solid() {
    const address = await exported('tests/solid')
    const page = await open(address)
    await pass(page, 60)
    await looksLike(page, 'tests/solid/checks/start.png', [640, 360])
    await page.keyboard.down('KeyD'); await pass(page, 160); await page.keyboard.up('KeyD')
    await looksLike(page, 'tests/solid/checks/hill.png', [640, 360])
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])
    await page.close()
  }

  // The file with the tiles comes with the page, and what is drawn from it goes from one block of them to the next.
  async function tiles() {
    const address = await exported('tests/tiles')
    const page = await open(address)
    await pass(page, 40)
    await looksLike(page, 'tests/tiles/checks/start.png', [640, 360])
    await page.keyboard.down('KeyD'); await pass(page, 300); await page.keyboard.up('KeyD')
    await looksLike(page, 'tests/tiles/checks/wall.png', [640, 360])
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', [page.said, await trouble(page)])
    await page.close()
  }

  // A player who chooses other keys. The page is 320 by 180, and the game 800 by 600 in its middle.
  async function keys() {
    const address = await exported('tests/keys')
    const player = await browser.newContext(), page = await open(address, undefined, player)
    const at = (x, y) => [40 + x * 0.3, y * 0.3]
    const tap = async key => { await page.keyboard.press(key); await pass(page, 2) }
    const play = async () => { await tap('t'); return JSON.parse(/\{.*/.exec(page.told.at(-1) ?? '')?.[0] ?? '{}') }
    // Whether the browser would still do what it does with this key, such as loading the page again.
    const isLeft = code => page.evaluate(code => {
      const left = dispatchEvent(new KeyboardEvent('keydown', { code, key: code, cancelable: true }))
      dispatchEvent(new KeyboardEvent('keyup', { code, key: code })); pass(2)
      return left
    }, code)
    // A click that begins and ends between two ticks.
    const click = async (button, x, y) => { await page.mouse.move(...at(x, y)); await page.mouse.down({ button }); await page.mouse.up({ button }); await pass(page, 2) }

    await pass(page, 2)
    check('F5 stays with the browser at first', await isLeft('F5') && (await play()).jumps === 0)
    await click('left', 10, 10)
    check('a click is a key', (await play()).shots === 1, await play())
    await tap('Escape')
    await click('left', 470, 315)
    check('a click in the menu is none', (await play()).shots === 1)
    // That was the new key, too.
    check('the next key is the one for the action', (await play()).note === 'T is for jump and tell', await play())
    await click('left', 470, 315)
    check('F5 can be a key', !await isLeft('F5') && (await play()).note === '', await play())
    const jumps = async what => { const before = (await play()).jumps; await what(); return (await play()).jumps - before }
    check('and belongs to the game then', await jumps(async () => { if (await isLeft('F5')) throw new Error('F5 is left to the browser') }) === 1)
    check('but the others do not', await isLeft('F6') && await isLeft('F12'))

    // It is kept for the next visit.
    await page.close()
    const again = await open(address, undefined, player)
    await pass(again, 2)
    check('the key is there again', !await again.evaluate(() => { const left = dispatchEvent(new KeyboardEvent('keydown', { code: 'F5', key: 'F5', cancelable: true })); pass(2); return left }))
    await again.evaluate(() => { dispatchEvent(new KeyboardEvent('keyup', { code: 'F5', key: 'F5' })) })
    await again.keyboard.press('t'); await pass(again, 2)
    check('and works', JSON.parse(/\{.*/.exec(again.told.at(-1) ?? '')?.[0] ?? '{}').jumps === 1, again.told)

    // Quick clicks of the other buttons aren't lost.
    for (const [button, name] of [['right', 'Mouse right'], ['middle', 'Mouse middle']]) {
      const here = await open(address, undefined, await browser.newContext())
      const press = async (x, y, button) => { await here.mouse.move(...at(x, y)); await here.mouse.down({ button }); await here.mouse.up({ button }); await pass(here, 2) }
      await pass(here, 2); await here.keyboard.press('Escape'); await pass(here, 2)
      await press(470, 315, 'left'); await press(10, 10, button); await press(10, 10, button)
      await here.keyboard.press('t'); await pass(here, 2)
      const told = JSON.parse(/\{.*/.exec(here.told.at(-1) ?? '')?.[0] ?? '{}')
      check(`${name} can be a key`, told.jumps === 1 && told.landings === 1, told)
      check('nothing went wrong', here.said.length === 0, here.said)
      await here.close()
    }
    check('nothing went wrong', again.said.length === 0 && await trouble(again) === '', [again.said, await trouble(again)])
  }

  // Two pages in a room. Its session tells what is going on there. Here time passes as it does, so nothing else is drawn meanwhile, and the
  // pages are tiny: without a graphics card, all pages of a browser wait while a large picture is drawn in one of them.
  async function rooms() {
    const url = await exported('tests/players')
    const env = { ...process.env, TMPDIR: temporary }; delete env.XDG_RUNTIME_DIR
    const run = (...args) => new Promise(done => {
      const p = spawn(path.join(home, 'bin/systole'), [...args, '--session', 'pages'], { cwd: home, env, stdio: ['ignore', 'pipe', 'inherit'] })
      let said = ''; p.stdout.on('data', data => { said += data }); p.on('close', () => { const r = JSON.parse(said); done(r.data ?? r.error) })
    })
    // What a page is doing goes with what is wrong. What takes long is told in any case, because that is the first thing to know if it fails later.
    const doing = page => page.evaluate(() => ({ loading: !document.querySelector('#loading').hidden, loaded: document.querySelector('#loading').value, trouble: document.querySelector('#trouble').textContent, hidden: document.hidden, since: Math.round(performance.now()) })).then(d => ({ ...d, said: page.said }), String)
    const soon = async (what, good, page) => {
      const began = Date.now(); let seen
      while (!(seen = await good()).good && Date.now() < began + 60000) await new Promise(done => setTimeout(done, 100))
      const took = Date.now() - began
      if (took > 10000) console.log(`it took ${took} ms: ${what}`)
      check(what, seen.good, seen.good ? '' : [seen.seen, page && await doing(page)])
    }
    const status = async () => (await run('status')).room
    const xs = async () => Object.fromEntries((await run('list', '--has', 'hero', '--fields', 'seat,transform.pos')).entities.map(e => [e.seat.number, e['transform.pos'].x]))
    const visit = async room => {
      const page = listen(await browser.newPage()); await page.setViewportSize({ width: 160, height: 90 })
      page.heard = []; page.on('websocket', w => w.on('framereceived', f => { if (/"say":"(welcome|world|no)"/.test(f.payload)) page.heard.push(JSON.parse(f.payload)) }))
      await page.goto(`${url}?room=${encodeURIComponent(room)}`)
      return page
    }
    // Nobody is at home yet. The browser itself complains about that.
    const free = await new Promise(done => { const s = require('net').createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => done(port)) }) })
    const one = await visit(`ws://localhost:${free}`)
    await soon('a page asks for a room that isn\'t there yet', async () => ({ good: one.said.some(t => t.includes('WebSocket')), seen: one.said }))
    check('and goes on asking', await trouble(one) === '', await trouble(one))
    const opened = await run('host', path.join(home, 'tests/players'), '--port', `${free}`)
    check('a room opens', opened.room?.state === 'empty', opened)
    try {
      await soon('the page comes in', async () => { const seen = await status(); return { good: seen.players === 1, seen } }, one)
      // It went on asking until the room was open, and that can take a while.
      one.said = []
      const two = await visit(`ws://localhost:${free}`)
      await soon('another page is another player', async () => { const seen = await xs(); return { good: Object.keys(seen).join() === '1,2', seen } }, two)
      // Both walk into each other.
      await Promise.all([one.keyboard.down('ArrowRight'), two.keyboard.down('ArrowLeft')])
      await soon('what they do gets to the room', async () => { const seen = await xs(); return { good: Math.abs(seen[1] - seen[2]) < 0.9, seen } }, two)
      await Promise.all([one.keyboard.up('ArrowRight'), two.keyboard.up('ArrowLeft')])
      for (const key of ['ArrowRight', 'ArrowUp', 'ArrowLeft', 'Enter', 'ArrowDown', 'ArrowRight']) { await two.keyboard.press(key, { delay: 150 }); await one.keyboard.press(key, { delay: 70 }) }
      const before = (await status()).tick
      await soon('time passes in the room', async () => { const seen = await status(); return { good: seen.tick > before + 250, seen } })
      check('all have the same world', (await status()).repaired === 0, await status())
      // A page that is loaded again has the same seat, and a hero of the same player.
      const key = two.heard[0].key
      two.heard = []; await two.reload()
      await soon('a page that is loaded again gets its seat back', async () => ({ good: two.heard.length > 0, seen: two.heard }), two)
      check('it is the same one', two.heard[0]?.player === 2 && two.heard[0].key === key, two.heard.map(h => [h.say, h.player]))
      await two.close()
      await soon('a page that is closed leaves the room after a while', async () => { const seen = await xs(); return { good: Object.keys(seen).join() === '1', seen } })
      check('nothing went wrong', one.said.length === 0 && await trouble(one) === '' && one.heard.length === 1, [one.said, await trouble(one), one.heard.map(h => [h.say, h.tick])])
      const lost = await visit('http://example.com')
      await soon('an address that is none is refused with words', async () => { const seen = await trouble(lost); return { good: seen.includes('begin with ws://'), seen } }, lost)
      await lost.close()
    } finally { await run('stop'); await one.close() }
  }

  const parts = { rooms, coins, trouble: troubled, exported: twice, stretched, courtyard, forest, materials, solid, tiles, keys }
  const wanted = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(parts)
  const alone = wanted.indexOf('rooms')
  if (alone >= 0) { wanted.splice(alone, 1); await rooms().catch(e => { wrong++; console.log('WRONG: rooms stopped:', e) }) }
  // In twos, because each one builds its game first.
  const next = async () => { for (let name; (name = wanted.shift());) await parts[name]().catch(e => { wrong++; console.log(`WRONG: ${name} stopped:`, e) }) }
  await Promise.all([next(), next()])
  await browser.close()
}

main().catch(e => { wrong++; console.log(e) }).finally(() => {
  fs.rmSync(temporary, { recursive: true, force: true })
  console.log(`browser: ${checks} checks, ${wrong} wrong`)
  process.exit(wrong ? 1 : 0)
})
