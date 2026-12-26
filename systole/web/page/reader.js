// Reads sound files for the mixer, in a worker of its own. See mixer.js.
import { openProgram } from './program.js'

let ready
onmessage = async ({ data }) => {
  if (data instanceof WebAssembly.Module) { ready = open(data); return }
  const { name, turn } = data, read = await ready
  const file = await fetch(`assets/${name.split('/').map(encodeURIComponent).join('/')}`)
  const sound = read(new Uint8Array(file.ok ? await file.arrayBuffer() : 0))
  postMessage({ name, turn, ...sound }, [sound.samples.buffer])
}

async function open(module) {
  let sound
  const program = await openProgram(module, {
    systole_sound(rate, channels, at, n) { sound = { rate, channels, samples: new Int16Array(program.memory.buffer, at >>> 0, n).slice() } },
  })
  return data => { program.call('systole_read_sound', undefined, [data]); return sound }
}
