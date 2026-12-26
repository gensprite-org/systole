// Runs a program that Blood has made for browsers.

const encoder = new TextEncoder(), decoder = new TextDecoder()
export const toBytes = text => encoder.encode(text), toText = bytes => decoder.decode(bytes)

// What Blood calls the reasons to stop, by their numbers.
const REASONS = [
  '', 'integer_overflow', 'division_by_zero', 'shift_out_of_bounds', 'bounds_check', 'requires_violation', 'ensures_violation', 'arena_out_of_memory',
  'step_budget_exceeded', 'assertion_failed', 'utf8_boundary', 'heap_budget_exceeded', 'callback_off_thread', 'host_memory_limit', 'host_depth_limit',
  'buffer_copy_budget_exceeded', 'host_step_limit', 'empty_read', 'use_after_free', 'double_free', 'change_under_view', 'deadlock',
]
// What the engine says before it stops a tick itself starts with this, and ends with the line. See `systole.STOPPED`.
const STOPPED = encoder.encode('systole stopped the tick: ')

// The innermost function of Blood code in a list of calls. The compiler calls `tick` of `coins` something like
// `blood$coins_coins.tick$` and 32 digits, with some more before them if it was made for certain types.
function functionIn(calls) {
  const full = /blood\$([^\s$]+)\$[0-9a-f]{32}/.exec(calls)?.[1].replace(/_[0-9a-f]{20,}$/, '') ?? ''
  return /^(.+)_(\1\..+)$/.exec(full)?.[2] ?? full
}

// Starts a program. `imports` are functions for it, which get the program first and then what it gives them. It may only call
// those that are there.
export async function openProgram(module, imports) {
  const p = new Program()
  const env = Object.fromEntries(WebAssembly.Module.imports(module).map(({ name }) => [name, imports[name] ?? (() => { throw new Error(`nobody does \`${name}\` here`) })]))
  p.exports = (await WebAssembly.instantiate(module, { env })).exports
  p.exports.__wasm_call_ctors?.()
  p.quiet = p.lastWords().at
  return p
}

class Program {
  get memory() { return this.exports.memory }
  // A part of its memory, until it next runs.
  bytes(at, n) { return new Uint8Array(this.memory.buffer, at >>> 0, n >>> 0) }
  text(at, n) { return toText(this.bytes(at, n)) }

  // Calls one of its functions with a `thing` that it has made, if it wants one, and pieces of data, which it only has for as long as
  // the call takes.
  call(name, thing, pieces = [], ...others) {
    const places = pieces.map(data => {
      const at = this.exports.blood_alloc(data.byteLength, 16) >>> 0
      this.bytes(at, data.byteLength).set(new Uint8Array(data.buffer, data.byteOffset, data.byteLength))
      return [at, data.length]
    })
    const answer = this.exports[name](...(thing === undefined ? [] : [thing]), ...places.flat(), ...others)
    places.forEach(([at], i) => this.exports.blood_free(at, pieces[i].byteLength))
    return answer
  }

  // The last thing in its memory that looks like what the engine says before it stops.
  lastWords() {
    const all = new Uint8Array(this.memory.buffer)
    for (let at = all.length; (at = all.lastIndexOf(STOPPED[0], at - 1)) >= 0;) {
      if (STOPPED.every((c, i) => all[at + i] === c)) return { at, text: toText(all.subarray(at, Math.max(all.indexOf(10, at), at))) }
      if (at === 0) break
    }
    return { at: -1, text: '' }
  }

  // Why it stopped, or nothing if that isn't what `e` is about. Blood notes a number for the reason first.
  stop(e) {
    const at = this.exports.__blood_last_trap_ptr?.() >>> 0
    if (!(e instanceof WebAssembly.RuntimeError) || !at) return undefined
    const words = this.lastWords(), name = functionIn(e.stack ?? '')
    return { reason: REASONS[new Uint32Array(this.memory.buffer, at, 1)[0]] || e.message, where: name && ` in ${name}`, words: words.at === this.quiet ? '' : words.text }
  }

  // The same as a game on a computer prints it.
  reason(e) {
    const s = this.stop(e)
    return s ? `${s.words && `${s.words}\n`}blood trap: ${s.reason}${s.where}` : String(e)
  }

  // The same for a player.
  explained(e) {
    const s = this.stop(e)
    return s ? new Error(s.words ? `The game stopped: ${s.words.slice(STOPPED.length)}` : `The game crashed${s.where}.`, { cause: this.reason(e) }) : e
  }
}
