// The page of a session: `systole start --web` runs its games in workers beside this page, and shows here what a window would show.
// The session's half is pkg/cli/tab.blood, which says what each question means.
import { gpuImports, openGpu } from './gpu.js'
import { keyName } from './keys.js'
import { openProgram, toBytes, toText } from './program.js'
import { Sound } from './sound.js'

const canvas = document.querySelector('canvas'), box = document.querySelector('#trouble')
const me = crypto.randomUUID()
const workers = new Map()
let over = false, sound

function tell(words) { box.textContent = words; box.hidden = !words }

// Gives up for good.
function finish(words) {
  if (over) return
  over = true
  tell(words)
  for (const worker of workers.values()) worker.terminate()
  workers.clear()
  sound?.end()
  document.exitPointerLock?.()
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

// What the player has done since the session was last told.
const down = new Map()
const point = { x: 0, y: 0, press: false, release: false, right: false, scroll: 0, dx: 0, dy: 0 }
let pressed = [], released = [], typed = [], moved = false, wantsMouse = false

function gathered(seen, known, gone) {
  const beat = { seen, known, pressed, released, typed, point: moved ? { ...point } : null, gone }
  pressed = []; released = []; typed = []; moved = false
  Object.assign(point, { press: false, release: false, scroll: 0, dx: 0, dy: 0 })
  return beat
}

const NOT_TYPED = ['shift', 'control', 'alt', 'f11']

function listen() {
  addEventListener('keydown', e => {
    const name = keyName(e)
    // With these two, keys are for the browser.
    if (over || !name || e.metaKey || (e.ctrlKey && name !== 'control')) return
    e.preventDefault()
    if (!down.has(e.code)) {
      if (![...down.values()].includes(name)) pressed.push(name)
      down.set(e.code, name)
    }
    // A key that is held down types again and again. Games know the letters of an American keyboard.
    if (NOT_TYPED.includes(name)) return
    const letter = name.length === 1 && e.shiftKey ? name.toUpperCase() : name
    typed.push(name === 'space' ? ' ' : /^[!-~]$/.test(e.key) ? e.key : letter)
  })
  const up = code => {
    const name = down.get(code)
    if (!name) return
    down.delete(code)
    if (![...down.values()].includes(name)) released.push(name)
  }
  addEventListener('keyup', e => up(e.code))
  // Nobody tells the page when a key goes up in another window.
  addEventListener('blur', () => { for (const code of [...down.keys()]) up(code) })

  let isLeft = false
  const isHeld = () => document.pointerLockElement === canvas
  const at = e => {
    // Only moves say how far the mouse went.
    if (isHeld()) { if (e.type === 'pointermove') { point.dx += e.movementX; point.dy += e.movementY } } else { point.x = e.clientX; point.y = e.clientY }
    // While one button is held, the others only show up here.
    if (e.buttons & 1 && !isLeft) point.press = true
    if (!(e.buttons & 1) && isLeft) point.release = true
    isLeft = (e.buttons & 1) !== 0
    point.right = (e.buttons & 2) !== 0
    moved = true
  }
  canvas.addEventListener('pointermove', at)
  canvas.addEventListener('pointerdown', e => {
    at(e)
    // Browsers give the mouse away only when somebody clicks.
    if (wantsMouse && !isHeld()) canvas.requestPointerLock()?.catch?.(() => {}); else if (!isHeld()) canvas.setPointerCapture(e.pointerId)
  })
  canvas.addEventListener('pointerup', at)
  canvas.addEventListener('contextmenu', e => e.preventDefault())
  canvas.addEventListener('wheel', e => {
    e.preventDefault()
    // A step of a wheel is 120. Trackpads tell of pixels.
    point.scroll += e.wheelDeltaY % 120 ? -e.deltaY / 10 : e.wheelDeltaY / 120
    moved = true
  }, { passive: false })
}

async function show() {
  const [gpu, module] = await Promise.all([openGpu(), firstProgram])
  gpu.device.addEventListener('uncapturederror', e => tell(e.error.message))
  gpu.device.lost.then(why => { if (why.reason !== 'destroyed') tell(`The browser lost the graphics card. Load the page again. (${why.message})`) })
  let program, names, sounds
  const imports = {
    ...gpuImports(gpu, canvas.getContext('webgpu'), () => program.memory),
    systole_names(at, n) { names = JSON.parse(program.text(at, n)) },
    systole_sounds(at, n) { sounds = JSON.parse(program.text(at, n)) },
  }
  program = await openProgram(module, imports)
  const viewer = program.exports.systole_viewer()
  sound = new Sound(module, document.querySelector('#hint'))
  // The shapes that it has, or the files that it needs.
  const named = files => { program.call('systole_name', viewer, [], files); return names }
  const bring = async name => {
    const file = await fetch(`assets/${name.split('/').map(encodeURIComponent).join('/')}`)
    program.call('systole_add_file', viewer, [toBytes(name), new Uint8Array(file.ok ? await file.arrayBuffer() : 0)])
  }
  listen()

  // `seen` is the picture that is here, and `code` changes when shapes and files have to be loaded again.
  let seen = 0, code = 0, playing = false, holds = false, isReady = false, isAsking = false, last = 0, isClosed = false
  const ask = async (gone = false) => {
    const beat = { beat: gathered(seen, named(0), gone), width: canvas.clientWidth, height: canvas.clientHeight }
    let answer
    // If the session is gone, somebody else says so.
    try { answer = await post('beat', JSON.stringify(beat)) } catch { return }
    const [line, picture] = answer.split('\n')
    const a = JSON.parse(line)
    tell(a.trouble ?? '')
    const isNews = a.playing !== playing || picture
    playing = a.playing
    if (a.trouble) return sound.hear([])
    if (a.code !== code) {
      code = a.code
      program.call('systole_forget', viewer)
      sound.forget()
      if (seen) { seen = 0; return }
    }
    seen = a.stamp
    if (picture) {
      isReady = false
      holds = program.call('systole_take_picture', viewer, [toBytes(picture)]) === 1
      program.call('systole_heard', viewer)
      // A model may turn out to need more files. None is worth a second try.
      const tried = new Set()
      for (let files; (files = named(1).filter(name => !tried.has(name))).length > 0;) {
        files.forEach(name => tried.add(name))
        await Promise.all(files.map(bring))
      }
      isReady = true
    }
    if (isNews) sound.hear(playing && canvas.dataset.sound !== 'off' ? sounds ?? [] : [])
    // A game that stands still needs no mouse, and nobody should have to look for theirs.
    wantsMouse = playing && holds
    if (!wantsMouse && document.pointerLockElement) document.exitPointerLock()
    if (a.wish === 'full-screen') (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {})
    if (a.wish !== 'close') return
    isClosed = true
    await ask(true)
    sound.end()
    tell('The game has closed its window. Load the page again to see it.')
  }

  const most = gpu.device.limits.maxTextureDimension2D
  const frame = now => {
    if (over || isClosed) return
    requestAnimationFrame(frame)
    const [width, height] = [canvas.clientWidth, canvas.clientHeight].map(n => Math.min(Math.max(Math.round(n * devicePixelRatio), 1), most))
    if (canvas.width !== width) canvas.width = width
    if (canvas.height !== height) canvas.height = height
    try {
      if (isReady) program.call('systole_paint', viewer, [], width, height)
      if (isAsking || (!playing && now - last < 30)) return
      last = now
      isAsking = true
      ask().catch(e => finish(program.reason(e))).finally(() => { isAsking = false })
    } catch (e) { finish(program.reason(e)) }
  }
  requestAnimationFrame(frame)
}

obey()
show().catch(e => { if (!over) tell(e.message) })
