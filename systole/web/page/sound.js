// Lets a page be heard. The game's own program mixes the sounds, as in a window on a computer, but in a worker, so that they don't
// stutter while the page draws.
export class Sound {
  // `hint` is an element that is shown while the browser wants a click first. `files` are the sound files by their names. Without them,
  // they are fetched from `assets/` when somebody is to hear them.
  constructor(module, hint, files) {
    this.module = module
    this.hint = hint
    this.files = files
    // Browsers keep a page silent until somebody has done something in it.
    for (const kind of ['pointerdown', 'keydown']) addEventListener(kind, () => this.wake(), true)
    // A game that nobody sees stands still.
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.context?.suspend(); else this.wake() })
  }

  wake() { if (this.context?.state === 'suspended' && !document.hidden) this.context.resume().catch(() => {}) }

  // Opens the way to the speakers. The mixer in its worker talks to `speaker.js` directly, which is where the browser fetches sound.
  begin() {
    // The rate of the mixer, whatever the speakers have.
    this.context = new AudioContext({ sampleRate: 48000 })
    this.mixer = new Worker('mixer.js', { type: 'module' })
    const { port1, port2 } = new MessageChannel()
    this.mixer.postMessage({ module: this.module, speaker: port1, files: this.files }, [port1])
    this.context.audioWorklet.addModule('speaker.js').then(() => {
      const speaker = new AudioWorkletNode(this.context, 'speaker', { numberOfInputs: 0, outputChannelCount: [2] })
      speaker.port.postMessage(port2, [port2])
      speaker.connect(this.context.destination)
    }).catch(e => console.error(e))
    // It may take a moment even if the browser wants no click.
    this.context.addEventListener('statechange', () => this.ask())
    setTimeout(() => { this.isLate = true; this.ask() }, 500)
  }

  ask() { this.hint.hidden = !(this.isLate && this.isWanted && this.context.state === 'suspended' && !document.hidden) }

  // Says what is to be heard from now on.
  hear(sounds) {
    this.isWanted = sounds.length > 0
    if (!this.context) { if (!this.isWanted) return; this.begin() }
    this.mixer.postMessage({ sounds })
    this.ask()
  }

  // Forgets all files, because they may have changed.
  forget() { this.mixer?.postMessage({ forget: true }) }

  // Is silent for good.
  end() {
    this.isWanted = false
    this.hint.hidden = true
    this.mixer?.terminate()
    if (this.context && this.context.state !== 'closed') this.context.close()
  }
}
