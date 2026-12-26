// What a player does with keys and the mouse, collected until the game is told: see `systole.Beat`.
import { keyName } from './keys.js'

const NOT_TYPED = ['shift', 'control', 'alt', 'f11']

export class Input {
  // Whether the game wants to hold the mouse, so that it stays in the page and only tells how far it was moved.
  wantsMouse = false
  down = new Map()
  pressed = []
  released = []
  typed = []
  moved = false
  point = { x: 0, y: 0, press: false, release: false, right: false, scroll: 0, dx: 0, dy: 0 }

  // Listens to the page around `canvas`. Keys that are `left` out stay with the browser.
  constructor(canvas, left = []) {
    this.canvas = canvas
    addEventListener('keydown', e => {
      const name = keyName(e)
      // With these two, keys are for the browser.
      if (this.isOver || !name || left.includes(name) || e.metaKey || (e.ctrlKey && name !== 'control')) return
      e.preventDefault()
      if (!this.down.has(e.code)) {
        if (![...this.down.values()].includes(name)) this.pressed.push(name)
        this.down.set(e.code, name)
      }
      // A key that is held down types again and again. Games know the letters of an American keyboard.
      if (NOT_TYPED.includes(name)) return
      const letter = name.length === 1 && e.shiftKey ? name.toUpperCase() : name
      this.typed.push(name === 'space' ? ' ' : /^[!-~]$/.test(e.key) ? e.key : letter)
    })
    addEventListener('keyup', e => this.up(e.code))
    // Nobody tells the page when a key goes up in another window.
    addEventListener('blur', () => { for (const code of [...this.down.keys()]) this.up(code) })

    let isLeft = false
    const at = e => {
      const { point } = this
      // Only moves say how far the mouse went.
      if (this.isHeld) { if (e.type === 'pointermove') { point.dx += e.movementX; point.dy += e.movementY } } else { point.x = e.clientX; point.y = e.clientY }
      // While one button is held, the others only show up here.
      if (e.buttons & 1 && !isLeft) point.press = true
      if (!(e.buttons & 1) && isLeft) point.release = true
      isLeft = (e.buttons & 1) !== 0
      point.right = (e.buttons & 2) !== 0
      this.moved = true
    }
    for (const kind of ['pointermove', 'pointerup', 'pointercancel']) canvas.addEventListener(kind, at)
    canvas.addEventListener('pointerdown', e => {
      at(e)
      // Browsers give the mouse away only when somebody clicks.
      if (this.wantsMouse && !this.isHeld) canvas.requestPointerLock?.()?.catch?.(() => {}); else if (!this.isHeld) canvas.setPointerCapture(e.pointerId)
    })
    canvas.addEventListener('contextmenu', e => e.preventDefault())
    canvas.addEventListener('wheel', e => {
      e.preventDefault()
      // A step of a wheel is 120. Trackpads tell of pixels.
      this.point.scroll += e.wheelDeltaY % 120 ? -e.deltaY / 10 : e.wheelDeltaY / 120
      this.moved = true
    }, { passive: false })
  }

  get isHeld() { return document.pointerLockElement === this.canvas }

  up(code) {
    const name = this.down.get(code)
    if (!name) return
    this.down.delete(code)
    if (![...this.down.values()].includes(name)) this.released.push(name)
  }

  // Lets the game hold the mouse from the next click on, or gives it back.
  hold(wants) {
    this.wantsMouse = wants
    if (!wants && document.pointerLockElement) document.exitPointerLock()
  }

  // All that has happened since the last time.
  take() {
    const { pressed, released, typed } = this, point = this.moved ? { ...this.point } : null
    this.pressed = []; this.released = []; this.typed = []; this.moved = false
    Object.assign(this.point, { press: false, release: false, scroll: 0, dx: 0, dy: 0 })
    return { pressed, released, typed, point }
  }

  // Leaves everything to the browser again.
  end() {
    this.isOver = true
    this.hold(false)
  }
}
