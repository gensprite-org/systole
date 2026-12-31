// Shows a game: what draws its pictures, what lets it be heard, and what it wants of the page. It is the same in the tab of a session
// and in an exported page. The program in it is the game's own, which has what draws, too.
import { gpuImports } from './gpu.js'
import { Input } from './input.js'
import { openProgram, toBytes } from './program.js'
import { Sound } from './sound.js'

// Opens what is on `canvas`. `imports` are for the program besides those that are needed here, and `sounds` the sound files, by their
// names in `assets/`, if they are here already.
export async function openScreen({ gpu, module, canvas, hint, imports = {}, sounds }) {
  const s = new Screen(gpu, canvas)
  s.program = await openProgram(module, {
    ...gpuImports(gpu, canvas.getContext('webgpu'), () => s.program.memory),
    systole_names(at, n) { s.names = JSON.parse(s.program.text(at, n)) },
    systole_sounds(at, n) { s.sounds = JSON.parse(s.program.text(at, n)) },
    ...imports,
  })
  s.viewer = s.program.exports.systole_viewer()
  s.sound = new Sound(module, hint, sounds)
  s.input = new Input(canvas)
  return s
}

// How many pictures may wait for the graphics card, if one takes it so many milliseconds. Browsers let up to five wait. If they are slow,
// everything that is done is seen late then, and other pages of the browser may not get to draw at all: on macOS without a graphics card,
// new ones waited for it for as long as this one played. A graphics card that keeps up with the screen needs no limit.
const mostWaiting = took => took > 50 ? 1 : took > 17 ? 2 : Infinity

class Screen {
  sounds = []
  tried = new Set()
  waiting = 0
  took = 0
  lastDone = 0

  constructor(gpu, canvas) {
    this.canvas = canvas
    this.queue = gpu.device.queue
    this.most = gpu.device.limits.maxTextureDimension2D
  }

  // The shapes that it has, which needn't be sent again.
  get known() { this.program.call('systole_name', this.viewer, [], 0); return this.names }

  // Has to be called when there is a new picture. `playing` says whether time goes by.
  turn(playing) {
    this.tried.clear()
    this.program.call('systole_heard', this.viewer)
    this.isHolding = this.program.exports.systole_holds(this.viewer) === 1
    this.program.call('systole_name', this.viewer, [], 2)
    this.input.functionKeys = this.names
    this.play(playing)
  }

  // A game that stands still is silent and needs no mouse, and nobody should have to look for theirs.
  play(playing) {
    this.sound.hear(playing && this.canvas.dataset.sound !== 'off' ? this.sounds : [])
    this.input.hold(playing && this.isHolding === true)
  }

  // The files in `assets/` that the picture needs. A model may turn out to need more, so ask again after bringing them. None is worth
  // a second try.
  missing() {
    this.program.call('systole_name', this.viewer, [], 1)
    const files = this.names.filter(name => !this.tried.has(name))
    for (const name of files) this.tried.add(name)
    return files
  }

  // Brings one of them. Without data there is no such file.
  bring(name, data) { this.program.call('systole_add_file', this.viewer, [toBytes(name), data ?? new Uint8Array()]) }

  // Forgets all files, because they may have changed.
  forget() {
    this.program.call('systole_forget', this.viewer)
    this.sound.forget()
  }

  // Makes the canvas as large as it is shown.
  fit() {
    const { canvas } = this
    const [width, height] = [canvas.clientWidth, canvas.clientHeight].map(n => Math.min(Math.max(Math.round(n * devicePixelRatio), 1), this.most))
    if (canvas.width !== width) canvas.width = width
    if (canvas.height !== height) canvas.height = height
  }

  // Draws, if that changes what is there. If too many pictures still wait, this one is left out, and the next one shows what is new.
  paint() {
    if (this.waiting >= mostWaiting(this.took)) return
    const began = performance.now()
    if (this.program.call('systole_paint', this.viewer, [], this.canvas.width, this.canvas.height) === 0) return
    this.waiting++
    // A picture that had to wait for the one before it began only when that was done.
    const done = () => {
      const now = performance.now()
      this.took = now - Math.max(began, this.lastDone)
      this.lastDone = now
      this.waiting--
    }
    this.queue.onSubmittedWorkDone().then(done, done)
  }

  // What has been done since the last time, and how large the page is, in pixels of the screen. Browsers count others for the mouse.
  beat(more) {
    const { canvas } = this, did = this.input.take()
    const across = canvas.width / (canvas.clientWidth || 1), down = canvas.height / (canvas.clientHeight || 1)
    if (did.point) for (const [name, by] of [['x', across], ['y', down], ['dx', across], ['dy', down]]) did.point[name] *= by
    return { ...did, ...more, took: this.took, window: { width: canvas.width, height: canvas.height } }
  }

  // Fills the whole screen, or stops that. Browsers allow it only just after a click or a key.
  fullScreen() { (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.())?.catch(() => {}) }

  end() {
    this.sound.end()
    this.input.end()
  }
}
