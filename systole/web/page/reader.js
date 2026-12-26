// Reads sound files for the mixer, in a worker of its own. See mixer.js.
import { openProgram } from './program.js'

let ready, files
onmessage = async ({ data }) => {
  if (data.module) { ready = open(data.module); files = data.files; return }
  const { name, turn } = data, read = await ready
  const sound = read(files ? files.get(name) ?? new Uint8Array() : await fetched(name))
  postMessage({ name, turn, ...sound }, [sound.samples.buffer])
}

async function fetched(name) {
  const file = await fetch(`assets/${name.split('/').map(encodeURIComponent).join('/')}`)
  return new Uint8Array(file.ok ? await file.arrayBuffer() : 0)
}

async function open(module) {
  let sound
  const program = await openProgram(module, {
    systole_sound(rate, channels, at, n) { sound = { rate, channels, samples: new Int16Array(program.memory.buffer, at >>> 0, n).slice() } },
  })
  return data => { program.call('systole_read_sound', undefined, [data]); return sound }
}
