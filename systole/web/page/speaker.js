// The end of the way to the speakers, on the browser's own thread for sound. It plays what the mixer sends, and asks for more in time.

// Frames that it asks for at once, and how many there should be: 60 milliseconds, as in a window.
const PART = 480, ENOUGH = 2880

registerProcessor('speaker', class extends AudioWorkletProcessor {
  constructor() {
    super()
    // What is here, how far the first part has been played, and the frames that are here or on their way.
    this.parts = []
    this.at = 0
    this.coming = 0
    this.port.onmessage = ({ data: mixer }) => {
      this.mixer = mixer
      mixer.onmessage = ({ data }) => this.parts.push(data)
    }
  }

  process(_, [[left, right]]) {
    for (let i = 0; i < left.length && this.parts.length > 0; i++) {
      left[i] = this.parts[0][this.at]
      right[i] = this.parts[0][this.at + 1]
      this.at += 2
      this.coming--
      if (this.at >= this.parts[0].length) { this.parts.shift(); this.at = 0 }
    }
    while (this.mixer && this.coming + PART <= ENOUGH) {
      this.mixer.postMessage(PART)
      this.coming += PART
    }
    return true
  }
})
