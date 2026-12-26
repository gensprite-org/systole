// Mixes the sounds of a game, in a worker beside its page. See sound.js.
import { openProgram, toBytes } from './program.js'

let program, mixer, speaker, wanted = []
// Files that have been asked for, and how often all were forgotten.
const asked = new Set()
let turn = 0
// Reading a file takes a moment, in which the others go on.
const reader = new Worker('reader.js', { type: 'module' })
reader.onmessage = ({ data }) => {
  if (data.turn === turn) program.call('systole_add_sound', mixer, [toBytes(data.name), data.samples], data.rate, data.channels)
}

async function begin(module) {
  program = await openProgram(module, {
    systole_names(at, n) { wanted = JSON.parse(program.text(at, n)) },
    systole_mixed(at, n) {
      const samples = new Float32Array(program.memory.buffer, at >>> 0, n).slice()
      speaker.postMessage(samples, [samples.buffer])
    },
  })
  mixer = program.exports.systole_mixer()
  speaker.onmessage = ({ data: frames }) => program.call('systole_mix', mixer, [], frames)
}

let ready
onmessage = async ({ data }) => {
  if (data.module) {
    speaker = data.speaker
    reader.postMessage({ module: data.module, files: data.files })
    ready = begin(data.module)
  }
  await ready
  if (data.forget) {
    turn++
    asked.clear()
    program.call('systole_forget_sounds', mixer)
  }
  if (!data.sounds) return
  program.call('systole_hear', mixer, [toBytes(JSON.stringify(data.sounds))])
  for (const name of wanted) if (!asked.has(name)) { asked.add(name); reader.postMessage({ name, turn }) }
}
