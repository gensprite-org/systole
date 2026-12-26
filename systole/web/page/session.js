// The page of a session: `systole start --web` runs its games in workers beside this page, and shows here what a window would show.
// The session's half is pkg/cli/tab.blood, which says what each question means.
import { openGpu } from './gpu.js'
import { toBytes, toText } from './program.js'
import { openScreen } from './screen.js'

const canvas = document.querySelector('canvas'), box = document.querySelector('#trouble')
const me = crypto.randomUUID()
const workers = new Map()
let over = false, screen

function tell(words) { box.textContent = words; box.hidden = !words }

// Gives up for good.
function finish(words) {
  if (over) return
  over = true
  tell(words)
  for (const worker of workers.values()) worker.terminate()
  workers.clear()
  screen?.end()
}

async function post(place, body) {
  const answer = await fetch(place, { method: 'POST', body })
  if (!answer.ok) throw new Error(`the session doesn't know \`${place}\``)
  return toText(new Uint8Array(await answer.arrayBuffer()))
}

// The program of the first game. It has what draws the pictures, too.
let found
const firstProgram = new Promise(done => { found = done })

async function begin(number) {
  const worker = new Worker('worker.js', { type: 'module' })
  workers.set(number, worker)
  // The session wants to know in which tick a game hangs, but not of each one.
  let last, timer
  worker.onmessage = ({ data }) => {
    last = data
    timer ??= setTimeout(() => { timer = undefined; post(`at/${number}`, JSON.stringify(last)).catch(() => {}) }, 200)
  }
  const crashed = why => post(`crashed/${number}`, JSON.stringify({ at: null, why: String(why) })).catch(() => {})
  worker.onerror = e => crashed(e.message ?? 'the browser could not start a worker')
  try {
    const module = await WebAssembly.compileStreaming(fetch(`programs/${number}.wasm`))
    found(module)
    worker.postMessage({ number, module })
  } catch (e) { crashed(e) }
}

// Does what the session wants, as long as there is one.
async function obey() {
  while (!over) {
    let orders
    try { orders = JSON.parse(await post('next', me)) } catch { return finish('The session is gone. `systole start --web` begins a new one.') }
    for (const { start, end, over: why } of orders) {
      if (start) begin(start)
      if (end) { workers.get(end)?.terminate(); workers.delete(end) }
      if (why) finish(why)
    }
  }
}

async function bring(name) {
  const file = await fetch(`assets/${name.split('/').map(encodeURIComponent).join('/')}`)
  screen.bring(name, new Uint8Array(file.ok ? await file.arrayBuffer() : 0))
}

async function show() {
  const [gpu, module] = await Promise.all([openGpu(), firstProgram])
  gpu.device.addEventListener('uncapturederror', e => tell(e.error.message))
  gpu.device.lost.then(why => { if (why.reason !== 'destroyed') tell(`The browser lost the graphics card. Load the page again. (${why.message})`) })
  screen = await openScreen({ gpu, module, canvas, hint: document.querySelector('#hint') })

  // `seen` is the picture that is here, and `code` changes when shapes and files have to be loaded again.
  let seen = 0, code = 0, playing = false, isReady = false, isAsking = false, last = 0, isClosed = false
  const ask = async (gone = false) => {
    let answer
    // If the session is gone, somebody else says so.
    try { answer = await post('beat', JSON.stringify(screen.beat({ seen, known: screen.known, gone }))) } catch { return }
    const [line, picture] = answer.split('\n')
    const a = JSON.parse(line)
    tell(a.trouble ?? '')
    const isNews = a.playing !== playing
    playing = a.playing
    if (a.trouble) return screen.play(false)
    if (a.code !== code) {
      code = a.code
      screen.forget()
      if (seen) { seen = 0; return }
    }
    seen = a.stamp
    if (picture) {
      isReady = false
      screen.program.call('systole_take_picture', screen.viewer, [toBytes(picture)])
      screen.turn(playing)
      for (let files; (files = screen.missing()).length > 0;) await Promise.all(files.map(bring))
      isReady = true
    } else if (isNews) screen.play(playing)
    if (a.wish === 'full-screen') screen.fullScreen()
    if (a.wish !== 'close') return
    isClosed = true
    await ask(true)
    screen.end()
    tell('The game has closed its window. Load the page again to see it.')
  }

  const frame = now => {
    if (over || isClosed) return
    requestAnimationFrame(frame)
    screen.fit()
    try {
      if (isReady) screen.paint()
      if (isAsking || (!playing && now - last < 30)) return
      last = now
      isAsking = true
      ask().catch(e => finish(screen.program.reason(e))).finally(() => { isAsking = false })
    } catch (e) { finish(screen.program.reason(e)) }
  }
  requestAnimationFrame(frame)
}

obey()
show().catch(e => { if (!over) tell(e.message) })
