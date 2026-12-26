#!/usr/bin/env node
// Plays the coin game in a real browser, and compares what it draws with the pictures of the native build at the same ticks.
// Needs `blood` and `python3` on the PATH, and Playwright with its Chromium. Run from anywhere: node tests/browser.cjs
// `node tests/browser.cjs FOLDER` takes a page that web/build.py has made already.
const { chromium } = require('playwright')
const { execFileSync } = require('child_process')
const fs = require('fs'), http = require('http'), os = require('os'), path = require('path')

const home = path.join(__dirname, '..')
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'systole-browser-'))
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' }
// A computer without a graphics card draws with SwiftShader. Chromium only shows that on a canvas with all of these.
const args = ['--enable-unsafe-webgpu', '--ignore-gpu-blocklist', '--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--enable-features=Vulkan', '--use-vulkan=swiftshader', '--disable-vulkan-surface']
let checks = 0, wrong = 0
const check = (what, good, seen) => { checks++; if (!good) { wrong++; console.log(`WRONG: ${what}${seen === undefined ? '' : `: ${seen}`}`) } }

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
}

// How many pixels differ by more than 8 in any color, as `systole shot --compare` counts them.
async function differences([a, b]) {
  const pixels = async url => {
    const image = new Image(); image.src = url; await image.decode()
    const flat = new OffscreenCanvas(image.width, image.height).getContext('2d'); flat.drawImage(image, 0, 0)
    return flat.getImageData(0, 0, image.width, image.height)
  }
  const [x, y] = [await pixels(a), await pixels(b)]
  if (x.width !== y.width || x.height !== y.height) return Infinity
  let n = 0
  for (let i = 0; i < x.data.length; i += 4) if ([0, 1, 2, 3].some(c => Math.abs(x.data[i + c] - y.data[i + c]) > 8)) n++
  return n
}

async function main() {
  const folder = process.argv[2] ? path.resolve(process.argv[2]) : path.join(temporary, 'coins')
  if (!process.argv[2]) execFileSync('python3', [path.join(home, 'web/build.py'), path.join(home, 'demos/coins'), folder], { stdio: 'inherit' })
  const server = http.createServer((request, answer) => {
    const file = path.join(folder, path.normalize(decodeURIComponent(request.url === '/' ? '/index.html' : request.url)))
    if (!fs.existsSync(file)) { answer.writeHead(404); answer.end(); return }
    answer.writeHead(200, { 'content-type': kinds[path.extname(file)] ?? 'application/octet-stream' }); answer.end(fs.readFileSync(file))
  })
  await new Promise(done => server.listen(0, 'localhost', done))
  const address = `http://localhost:${server.address().port}/`
  const browser = await chromium.launch({ args })
  const SMALL = { width: 320, height: 180 }, FULL = { width: 1280, height: 720 }
  const open = async before => {
    const page = await browser.newPage({ viewport: SMALL }); page.said = []
    page.on('console', m => { if (m.type() === 'error') page.said.push(m.text()) }); page.on('pageerror', e => page.said.push(String(e)))
    await page.addInitScript(holdTime); await before?.(page)
    await page.goto(address); await page.waitForFunction(() => isReady(), null, { polling: 50 })
    return page
  }
  const trouble = page => page.textContent('#trouble')
  // Ticks run while the picture is small, because drawing without a graphics card is slow.
  const looksLike = async (page, name) => {
    await page.setViewportSize(FULL)
    const drawn = await page.evaluate(() => picture())
    const saved = fs.readFileSync(path.join(home, 'demos/coins/checks', name))
    const n = await page.evaluate(differences, [drawn, `data:image/png;base64,${saved.toString('base64')}`])
    const kept = path.join(os.tmpdir(), `browser-${name}`)
    if (n * 100 > FULL.width * FULL.height) fs.writeFileSync(kept, Buffer.from(drawn.split(',')[1], 'base64'))
    check(`the picture is like ${name}`, n * 100 <= FULL.width * FULL.height, `${n} pixels differ, see ${kept}`)
    await page.setViewportSize(SMALL)
  }

  const plays = async () => {
    const page = await open()
    await page.evaluate(() => pass(1))
    await looksLike(page, 'start.png')
    await page.keyboard.down('ArrowRight')
    await page.evaluate(() => pass(60))
    // The other key for the same action, on a keyboard with Cyrillic letters. One of the two is enough to go on walking.
    await page.evaluate(() => dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyD', key: 'в' })))
    await page.keyboard.up('ArrowRight')
    await page.evaluate(() => pass(53))
    await looksLike(page, 'three-coins.png')
    check('nothing went wrong', page.said.length === 0 && await trouble(page) === '', page.said.join('\n'))
    await page.close()
  }

  const letsGo = async () => {
    const page = await open()
    const change = () => page.evaluate(() => { const before = picture(); pass(10); return [before, picture()] }).then(two => page.evaluate(differences, two))
    // The player falls from 3 m first. After that, only the edges of the coins move by themselves.
    await page.evaluate(() => pass(61))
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
    check('nothing went wrong', page.said.length === 0, page.said.join('\n'))
    await page.close()
  }

  const says = async (what, before, words) => {
    const page = await open(before), text = await trouble(page)
    check(what, words.every(w => text.includes(w)), text)
    await page.close()
  }

  await Promise.all([
    plays(), letsGo(),
    says('a browser without WebGPU is told so', page => page.addInitScript(() => Object.defineProperty(Navigator.prototype, 'gpu', { get: () => undefined })), ['no WebGPU']),
    says('a file that is missing is named', page => page.route('**/scenes/main.json', route => route.fulfill({ status: 404 })), ['scenes/main.json', '404']),
    says('a scene with a mistake is named', page => page.route('**/scenes/main.json', route => route.fulfill({ body: '{ "entities": [{ "id": "a", "colour": 1 }] }' })), ['`version` is required', 'no field `colour`']),
  ])
  await browser.close()
  server.close()
}

main().catch(e => { wrong++; console.log(e) }).finally(() => {
  fs.rmSync(temporary, { recursive: true, force: true })
  console.log(`browser: ${checks} checks, ${wrong} wrong`)
  process.exit(wrong ? 1 : 0)
})
