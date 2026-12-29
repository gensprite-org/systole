// What a player does with keys and the mouse, collected until the game is told: see `systole.Beat`.
import { isFunctionKey, keyName } from './keys.js'

// The keys with longer names that text can be written with. The engine has the same list.
const TYPED = ['enter', 'backspace', 'tab', 'escape', 'left', 'right', 'up', 'down', 'space']

export class Input {
  // Whether the game wants to hold the mouse, so that it stays in the page and only tells how far it was moved.
  wantsMouse = false
  // The function keys that the game has a use for. The others stay with the browser, for loading the page again and the like.
  functionKeys = []
  down = new Map()
  pressed = []
  released = []
  typed = []
  moved = false
  point = { x: 0, y: 0, press: false, release: false, right: false, scroll: 0, dx: 0, dy: 0 }

  // Listens to the page around `canvas`.
  constructor(canvas) {
    this.canvas = canvas
    addEventListener('keydown', e => {
      const name = keyName(e)
      // With these two, keys are for the browser.
      if (this.isOver || !name || (isFunctionKey(name) && !this.functionKeys.includes(name)) || e.metaKey || (e.ctrlKey && name !== 'control')) return
      e.preventDefault()
      if (!this.down.has(e.code)) {
        if (![...this.down.values()].includes(name)) this.pressed.push(name)
        this.down.set(e.code, name)
      }
      // A key that is held down types again and again. Games know the letters of an American keyboard.
      if (name.length > 1 && !TYPED.includes(name)) return
      const letter = name.length === 1 && e.shiftKey ? name.toUpperCase() : name
      this.typed.push(name === 'space' ? ' ' : /^[!-~]$/.test(e.key) ? e.key : letter)
    })
    addEventListener('keyup', e => this.up(e.code))
    // Nobody tells the page when a key goes up in another window.
    addEventListener('blur', () => { for (const code of [...this.down.keys()]) this.up(code) })

    let isLeft = false, isRight = false, isMiddle = false
    const at = e => {
      const { point } = this
      // Only moves say how far the mouse went.
      if (this.isHeld) { if (e.type === 'pointermove') { point.dx += e.movementX; point.dy += e.movementY } } else { point.x = e.clientX; point.y = e.clientY }
      // While one button is held, the others only show up here.
      if (e.buttons & 1 && !isLeft) point.press = true
      if (!(e.buttons & 1) && isLeft) point.release = true
      isLeft = (e.buttons & 1) !== 0
      // The game is only told whether the right one is down at the end, so a quick click has to be said in another way.
      const right = (e.buttons & 2) !== 0, middle = (e.buttons & 4) !== 0
      if (right && !isRight) this.rightPressed = true
      if (!right && isRight && this.rightPressed) { this.pressed.push('mouse_right'); this.released.push('mouse_right') }
      isRight = point.right = right
      if (middle !== isMiddle) (middle ? this.pressed : this.released).push('mouse_middle')
      isMiddle = middle
      this.moved = true
    }
    for (const kind of ['pointermove', 'pointerup', 'pointercancel']) canvas.addEventListener(kind, at)
    canvas.addEventListener('pointerdown', e => {
      at(e)
      // Browsers give the mouse away only when somebody clicks.
      if (this.wantsMouse && !this.isHeld) canvas.requestPointerLock?.()?.catch?.(() => {}); else if (!this.isHeld) canvas.setPointerCapture(e.pointerId)
    })
    canvas.addEventListener('contextmenu', e => e.preventDefault())
    // Browsers scroll with the middle button.
    canvas.addEventListener('mousedown', e => { if (e.button === 1) e.preventDefault() })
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

  // How all gamepads are held, or nothing if there are none and were none the last time. Browsers tell of one only after somebody has
  // pressed something on it, and only pages at `localhost` or with https.
  pads() {
    let all = []
    // A page inside of another one may not be allowed to ask.
    try { all = [...navigator.getGamepads?.() ?? []].filter(p => p?.connected && p.mapping === 'standard') } catch {}
    const had = this.hadPads
    this.hadPads = all.length > 0
    if (!had && !this.hadPads) return
    const list = (numbers, most) => Array.from(numbers).slice(0, most).map(x => Math.round(x * 1000) / 1000)
    return all.map(p => ({ buttons: list(p.buttons.map(b => b.value), 17), axes: list(p.axes, 4) }))
  }

  // All that has happened since the last time.
  take() {
    const { pressed, released, typed } = this, point = this.moved ? { ...this.point } : null, pads = this.pads()
    this.pressed = []; this.released = []; this.typed = []; this.moved = this.rightPressed = false
    Object.assign(this.point, { press: false, release: false, scroll: 0, dx: 0, dy: 0 })
    return { pressed, released, typed, point, pads }
  }

  // Leaves everything to the browser again.
  end() {
    this.isOver = true
    this.hold(false)
  }
}
