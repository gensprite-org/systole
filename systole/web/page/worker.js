// Runs one game of a session, beside the page that shows it, so that it can be stopped whatever it does.
import { openProgram, toBytes } from './program.js'

onmessage = async ({ data: { number, module } }) => {
  const place = `game/${number}`
  // The tick that runs, how many lines came from the session, what it answered in the middle of the last, and the reply.
  let at = null, turn = 0, answer = new Uint8Array(), reply = '', program
  const imports = {
    systole_reached(tick) { at = tick; postMessage({ turn, at }) },
    systole_ask_session(from, n) {
      // The game can't go on without the answer, so this waits for it.
      const question = new XMLHttpRequest()
      question.open('POST', place, false)
      question.responseType = 'arraybuffer'
      question.send(program.bytes(from, n).slice())
      answer = new Uint8Array(question.response)
      turn++
      return answer.length
    },
    systole_take_answer(to, n) { program.bytes(to, n).set(answer) },
    systole_reply(from, n) { reply = program.bytes(from, n).slice() },
  }
  try {
    program = await openProgram(module, imports)
    const game = program.exports.systole_game()
    for (;;) {
      const line = await fetch(place, { method: 'POST', body: reply })
      if (!line.ok) return
      reply = ''
      const request = new Uint8Array(await line.arrayBuffer())
      if (request.length === 0) continue
      at = null
      turn++
      program.call('systole_answer', game, [request])
    }
  } catch (e) {
    const why = program ? program.reason(e) : String(e)
    // Without a session there is nobody to tell.
    await fetch(`crashed/${number}`, { method: 'POST', body: toBytes(JSON.stringify({ at, why })) }).catch(() => {})
  }
}
