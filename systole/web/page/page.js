// Runs a game that `systole export --web` has built: brings it its files, tells it about keys, and lets it play and draw for every
// picture that the browser shows.
import { gpuImports, openGpu } from './gpu.js'

const canvas = document.querySelector('canvas')
const encoder = new TextEncoder(), decoder = new TextDecoder()
let stopped = false

// Ends the game and says why.
function stop(why) {
  if (stopped) return
  stopped = true
  console.error(why)
  const box = document.querySelector('#trouble')
  box.textContent = why instanceof Error ? why.message : String(why)
  box.hidden = false
}

// The keys that have a name in project.json, by the place they have on the keyboard. Letters and digits aren't here.
const KEYS = {
  Escape: 'escape', Enter: 'enter', NumpadEnter: 'enter', Space: 'space', Tab: 'tab', Backspace: 'backspace', ArrowLeft: 'left', ArrowRight: 'right',
  ArrowUp: 'up', ArrowDown: 'down', ShiftLeft: 'shift', ShiftRight: 'shift', ControlLeft: 'control', ControlRight: 'control', AltLeft: 'alt',
  AltRight: 'alt', Comma: ',', Period: '.', Slash: '/', Minus: '-', Equal: '=', F11: 'f11',
}

// A letter is the one that the key writes. On a keyboard that writes others, as a Cyrillic one, it is the one in its place.
function keyName(e) {
  if (/^[a-z]$/i.test(e.key)) return e.key.toLowerCase()
  if (/^Key[A-Z]$/.test(e.code)) return e.code[3].toLowerCase()
  if (/^Digit[0-9]$/.test(e.code)) return e.code[5]
  return KEYS[e.code] ?? ''
}

async function fetched(path) {
  const answer = await fetch(path)
  if (!answer.ok) throw new Error(`${path} could not be loaded (${answer.status}).`)
  return new Uint8Array(await answer.arrayBuffer())
}

async function run() {
  const [gpu, code, list] = await Promise.all([openGpu(), fetched('game.wasm'), fetched('files.json')])
  const paths = JSON.parse(decoder.decode(list))
  const files = await Promise.all(paths.map(path => fetched(`files/${path.split('/').map(encodeURIComponent).join('/')}`)))
  gpu.device.addEventListener('uncapturederror', e => stop(e.error))
  gpu.device.lost.then(why => { if (why.reason !== 'destroyed') stop(`The browser lost the graphics card. Load the page again to play. (${why.message})`) })

  let game
  const env = {
    ...gpuImports(gpu, canvas.getContext('webgpu'), () => game.memory),
    systole_say: (at, n) => stop(decoder.decode(new Uint8Array(game.memory.buffer, at >>> 0, n >>> 0))),
  }
  game = (await WebAssembly.instantiate(code, { env })).instance.exports
  game.__wasm_call_ctors?.()
  // Calls the program with pieces of data, which it only has for as long as the call takes.
  const given = (pieces, call) => {
    const places = pieces.map(data => {
      const at = game.blood_alloc(data.length, 16) >>> 0
      new Uint8Array(game.memory.buffer, at, data.length).set(data)
      return [at, data.length]
    })
    call(...places.flat())
    for (const [at, n] of places) game.blood_free(at, n)
  }

  const page = game.systole_open()
  paths.forEach((path, i) => given([encoder.encode(path), files[i]], (...data) => game.systole_file(page, ...data)))
  if (!game.systole_start(page)) return

  const project = JSON.parse(decoder.decode(files[paths.indexOf('project.json')]))
  const used = new Set(Object.values(project.actions ?? {}).flat())
  const down = new Map()
  const turn = (name, pressed) => given([encoder.encode(name)], (...data) => game.systole_key(page, ...data, pressed ? 1 : 0))
  addEventListener('keydown', e => {
    const name = keyName(e)
    // With these two, keys are for the browser.
    if (stopped || !used.has(name) || e.metaKey || (e.ctrlKey && name !== 'control')) return
    e.preventDefault()
    if (e.repeat || down.has(e.code)) return
    down.set(e.code, name)
    turn(name, true)
  })
  addEventListener('keyup', e => {
    const name = down.get(e.code)
    if (stopped || !name) return
    down.delete(e.code)
    if (![...down.values()].includes(name)) turn(name, false)
  })
  // Nobody tells the page when a key goes up in another window.
  addEventListener('blur', () => { down.clear(); if (!stopped) game.systole_let_go(page) })

  const most = gpu.device.limits.maxTextureDimension2D
  let before
  const beat = now => {
    if (stopped) return
    const [width, height] = [canvas.clientWidth, canvas.clientHeight].map(n => Math.min(Math.max(Math.round(n * devicePixelRatio), 1), most))
    if (canvas.width !== width) canvas.width = width
    if (canvas.height !== height) canvas.height = height
    try { game.systole_beat(page, (now - (before ?? now)) / 1000, width, height) } catch (e) { stop(crash(game, e)); return }
    before = now
    requestAnimationFrame(beat)
  }
  requestAnimationFrame(beat)
}

// Blood notes which function it stopped in: a kind, an expression, and where the name of the function is and how long.
function crash(game, e) {
  const at = game.__blood_last_trap_ptr?.() >>> 0
  if (!(e instanceof WebAssembly.RuntimeError) || !at) return e
  const [, , name, n] = new Uint32Array(game.memory.buffer, at, 4)
  return n ? new Error(`The game crashed in ${decoder.decode(new Uint8Array(game.memory.buffer, name, n))}.`) : e
}

run().catch(stop)
