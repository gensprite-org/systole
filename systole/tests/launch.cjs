// Starts a browser for the tests that need one, and what they do in its pages. Needs Playwright with its Chromium.
const { chromium } = require('playwright')

// Computers of tests have no graphics card, so the browser has to do its work with SwiftShader, or with WARP on Windows. Which
// words it wants for that, also to show the result on a canvas, differs from system to system.
const always = ['--enable-unsafe-webgpu', '--ignore-gpu-blocklist']
const ways = [
  ['--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader', '--enable-features=Vulkan', '--use-vulkan=swiftshader', '--disable-vulkan-surface'],
  ['--use-webgpu-adapter=swiftshader', '--use-angle=swiftshader'],
  ['--use-angle=d3d11-warp'],
  ['--use-angle=swiftshader'],
  [],
]

// Fills a canvas with red. Answers what does the work, or nothing.
async function fill() {
  const adapter = await navigator.gpu?.requestAdapter()
  if (!adapter) return ''
  const device = await adapter.requestDevice(), format = navigator.gpu.getPreferredCanvasFormat()
  const canvas = document.createElement('canvas')
  canvas.style = 'position: fixed; inset: 0; width: 100%; height: 100%'
  document.body.replaceChildren(canvas)
  const context = canvas.getContext('webgpu')
  context.configure({ device, format })
  const commands = device.createCommandEncoder()
  commands.beginRenderPass({ colorAttachments: [{ view: context.getCurrentTexture().createView(), loadOp: 'clear', clearValue: [1, 0, 0, 1], storeOp: 'store' }] }).end()
  device.queue.submit([commands.finish()])
  await device.queue.onSubmittedWorkDone()
  await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
  return `${adapter.info.vendor} ${adapter.info.architecture} ${adapter.info.description}`.trim() || 'something without a name'
}

// Whether the middle of a picture is red.
async function isRed(url) {
  const image = new Image(); image.src = url; await image.decode()
  const flat = new OffscreenCanvas(image.width, image.height).getContext('2d'); flat.drawImage(image, 0, 0)
  const [r, g, b] = flat.getImageData(image.width >> 1, image.height >> 1, 1, 1).data
  return r > 200 && g < 50 && b < 50
}

// Starts a browser that draws. `more` are further words for it.
exports.launch = async (more = []) => {
  const failed = []
  for (const way of ways) {
    const browser = await chromium.launch({ args: [...always, ...way, ...more] })
    try {
      const page = await browser.newPage({ viewport: { width: 100, height: 100 } })
      // Browsers have WebGPU only for pages that they trust, such as files.
      await page.goto(require('url').pathToFileURL(__filename).href)
      const who = await page.evaluate(fill)
      const works = who !== '' && await page.evaluate(isRed, `data:image/png;base64,${(await page.screenshot()).toString('base64')}`)
      await page.close()
      if (works) { if (failed.length > 0) console.log(`the browser draws with ${who}, after it was told ${way.join(' ') || 'nothing'}`); return browser }
      failed.push(`${way.join(' ')}: ${who ? `${who}, but nothing is shown` : 'no graphics card'}`)
    } catch (e) { failed.push(`${way.join(' ')}: ${e.message.split('\n')[0]}`) }
    await browser.close().catch(() => {})
  }
  throw new Error(`this browser can't draw here:\n${failed.join('\n')}`)
}

// What this browser does for a page that wants to hold the mouse: nothing, or it tells how far the mouse moves, or it tells something
// wrong. Without a window, that differs from system to system. The page here has none of the engine's code.
exports.holdsMouse = async browser => {
  const page = await browser.newPage()
  await page.setContent('<canvas width="300" height="300"></canvas>')
  await page.evaluate(() => {
    const canvas = document.querySelector('canvas')
    window.moves = []
    canvas.onpointerdown = () => canvas.requestPointerLock().catch(() => {})
    canvas.onpointermove = e => { if (document.pointerLockElement) moves.push(e.movementX) }
  })
  await page.mouse.click(100, 100)
  let answer = 'nothing'
  if (await page.waitForFunction(() => document.pointerLockElement !== null, null, { timeout: 3000 }).then(() => true, () => false)) {
    await page.mouse.move(130, 100); await page.mouse.move(150, 100)
    await page.waitForTimeout(300)
    const moves = await page.evaluate(() => moves)
    answer = moves.reduce((a, b) => a + b, 0) === 50 ? 'moves' : `${JSON.stringify(moves)} instead of [30,20]`
  }
  await page.close()
  return answer
}

// Writes down in `heard` what the page plays, left and right. It runs before the page's own code.
exports.record = () => {
  const code = `registerProcessor('record', class extends AudioWorkletProcessor {
    process([sides]) { if (sides.length > 0) this.port.postMessage(sides.map(side => Array.from(side))); return true }
  })`
  window.heard = [[], []]
  const connect = AudioNode.prototype.connect
  AudioNode.prototype.connect = function (to, ...others) {
    if (to instanceof AudioDestinationNode) this.context.audioWorklet.addModule(URL.createObjectURL(new Blob([code], { type: 'text/javascript' }))).then(() => {
      const recorder = new AudioWorkletNode(this.context, 'record', { numberOfOutputs: 0 })
      recorder.port.onmessage = ({ data }) => data.forEach((side, i) => window.heard[i].push(...side))
      connect.call(this, recorder)
    })
    return connect.call(this, to, ...others)
  }
}

// How many pixels differ by more than 8 in any color.
exports.differences = async ([a, b]) => {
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

// Prints a picture for whoever only has the log of a test: small, as an address that any browser opens.
exports.print = async (page, what, url) => console.log(`${what}: ${await page.evaluate(async url => {
  const image = new Image(); image.src = url; await image.decode()
  const small = new OffscreenCanvas(480, Math.round(480 * image.height / image.width)); small.getContext('2d').drawImage(image, 0, 0, small.width, small.height)
  const bytes = new Uint8Array(await (await small.convertToBlob({ type: 'image/webp', quality: 0.7 })).arrayBuffer())
  return `data:image/webp;base64,${btoa(Array.from(bytes, b => String.fromCharCode(b)).join(''))}`
}, url)}`)

// Asks for a number until it has stayed the same for half a second, for at most 10 seconds. Some browsers tell pages of movements that
// nobody has made, and take a while to do so.
exports.settled = async ask => {
  let last = await ask()
  for (let same = 0, end = Date.now() + 10000; same < 5 && Date.now() < end;) {
    await new Promise(done => setTimeout(done, 100))
    const now = await ask()
    same = now === last ? same + 1 : 0
    last = now
  }
  return last
}
