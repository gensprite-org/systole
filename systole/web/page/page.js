// Runs a game that `systole export --web` has built: brings it its files, tells it about keys, and lets it play and draw for every
// picture that the browser shows.
import { gpuImports, openGpu } from './gpu.js'
import { keyName } from './keys.js'
import { openProgram, toBytes, toText } from './program.js'

const canvas = document.querySelector('canvas')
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

async function fetched(path) {
  const answer = await fetch(path)
  if (!answer.ok) throw new Error(`${path} could not be loaded (${answer.status}).`)
  return new Uint8Array(await answer.arrayBuffer())
}

async function run() {
  const [gpu, code, list] = await Promise.all([openGpu(), fetched('game.wasm'), fetched('files.json')])
  const paths = JSON.parse(toText(list))
  const files = await Promise.all(paths.map(path => fetched(`files/${path.split('/').map(encodeURIComponent).join('/')}`)))
  gpu.device.addEventListener('uncapturederror', e => stop(e.error))
  gpu.device.lost.then(why => { if (why.reason !== 'destroyed') stop(`The browser lost the graphics card. Load the page again to play. (${why.message})`) })

  const game = await openProgram(await WebAssembly.compile(code), {
    ...gpuImports(gpu, canvas.getContext('webgpu'), () => game.memory),
    systole_say: (at, n) => stop(game.text(at, n)),
  })
  const page = game.exports.systole_open()
  paths.forEach((path, i) => game.call('systole_file', page, [toBytes(path), files[i]]))
  if (!game.exports.systole_start(page)) return

  const project = JSON.parse(toText(files[paths.indexOf('project.json')]))
  const used = new Set(Object.values(project.actions ?? {}).flat())
  const down = new Map()
  const turn = (name, pressed) => game.call('systole_key', page, [toBytes(name)], pressed ? 1 : 0)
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
  addEventListener('blur', () => { down.clear(); if (!stopped) game.exports.systole_let_go(page) })

  const most = gpu.device.limits.maxTextureDimension2D
  let before
  const beat = now => {
    if (stopped) return
    const [width, height] = [canvas.clientWidth, canvas.clientHeight].map(n => Math.min(Math.max(Math.round(n * devicePixelRatio), 1), most))
    if (canvas.width !== width) canvas.width = width
    if (canvas.height !== height) canvas.height = height
    try { game.exports.systole_beat(page, (now - (before ?? now)) / 1000, width, height) } catch (e) { stop(game.explained(e)); return }
    before = now
    requestAnimationFrame(beat)
  }
  requestAnimationFrame(beat)
}

run().catch(stop)
