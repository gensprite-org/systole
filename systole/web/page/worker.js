// Runs one game of a session, beside the page that shows it, so that it can be stopped whatever it does.
import { openProgram, toBytes } from './program.js'

onmessage = async ({ data: { number, module } }) => {
  // Browsers sometimes fail to send a long text, and don't say whether any of it has arrived. So each question to the session has a
  // number, and is asked again with the same one: the session then doesn't count it twice.
  let asked = 0
  const MOST_TRIES = 20, PAUSE = 50
  // The tick that runs, how many lines came from the session, what it answered in the middle of the last, and the reply.
  let at = null, turn = 0, answer = new Uint8Array(), reply = '', program
  // The last that it printed with `dbg`.
  let printed = []
  // Says something to the session, and waits for its next line. There is none if nobody wants this game any more.
  async function ask(body) {
    asked++
    for (let tries = 1; ; tries++) {
      try {
        const line = await fetch(`game/${number}/${asked}`, { method: 'POST', body })
        return line.ok ? new Uint8Array(await line.arrayBuffer()) : undefined
      } catch (e) {
        if (tries === MOST_TRIES) throw e
        await new Promise(done => setTimeout(done, PAUSE))
      }
    }
  }
  const imports = {
    systole_reached(tick) { at = tick; postMessage({ turn, at }) },
    systole_ask_session(from, n) {
      // The game can't go on without the answer, so this waits for it.
      const text = program.bytes(from, n).slice()
      asked++
      for (let tries = 1; ; tries++) {
        const question = new XMLHttpRequest()
        question.open('POST', `game/${number}/${asked}`, false)
        question.responseType = 'arraybuffer'
        try { question.send(text) } catch (e) {
          if (tries === MOST_TRIES) throw e
          for (const end = performance.now() + PAUSE; performance.now() < end;);
          continue
        }
        answer = new Uint8Array(question.response)
        break
      }
      turn++
      return answer.length
    },
    systole_take_answer(to, n) { program.bytes(to, n).set(answer) },
    systole_reply(from, n) { reply = program.bytes(from, n).slice() },
    systole_show_printed(from, n) {
      const text = program.text(from, n)
      console.log(text)
      printed = [...printed, ...text.split('\n')].slice(-10)
    },
  }
  try {
    program = await openProgram(module, imports)
    const game = program.exports.systole_game()
    for (;;) {
      const request = await ask(reply)
      if (!request) return
      reply = ''
      if (request.length === 0) continue
      at = null
      turn++
      program.call('systole_answer', game, [request])
      program.exports.systole_printed()
    }
  } catch (e) {
    const reason = program ? program.reason(e) : String(e)
    try { program?.exports.systole_printed?.() } catch { /* what it printed is lost, but not why it stopped */ }
    const why = [...printed, reason].join('\n')
    // Without a session there is nobody to tell.
    await fetch(`crashed/${number}`, { method: 'POST', body: toBytes(JSON.stringify({ at, why })) }).catch(() => {})
  }
}
