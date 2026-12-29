// Runs a game that `systole export --web` has built: brings it its files, tells it what the player does, and lets it play and draw for
// every picture that the browser shows.
import { openGpu } from './gpu.js'
import { Kept } from './kept.js'
import { toBytes, toText } from './program.js'
import { openScreen } from './screen.js'

const at = id => document.querySelector(id)
let over = false, screen

// The address of the room that this page is to join: `?room=` in its own address, or the one that the game came with.
function roomOf(about) {
  const address = new URLSearchParams(location.search).get('room') ?? about.room?.address ?? ''
  if (address !== '' && !/^wss?:\/\//.test(address)) throw new Error(`"${address}" isn't the address of a room. It has to begin with ws:// or wss://.`)
  return address
}

// The connection to a room. If it is lost, the page calls again every second, for as long as `lost` says so.
class Line {
  constructor(address, { open, hear, lost }) {
    const call = () => {
      if (over) return
      const line = this.line = new WebSocket(address)
      line.onopen = open
      line.onmessage = e => hear(e.data)
      line.onclose = () => { this.line = undefined; if (lost()) setTimeout(call, 1000) }
    }
    call()
  }

  tell(text) { if (this.line?.readyState === WebSocket.OPEN) this.line.send(text) }
}

// Ends the game, and says why.
function finish(words) {
  if (over) return
  over = true
  screen?.end()
  at('#loading').hidden = true
  at('#trouble').textContent = words
  at('#trouble').hidden = false
}

function stop(why) {
  if (!over) console.error(why instanceof Error && typeof why.cause === 'string' ? why.cause : why)
  finish(why instanceof Error ? why.message : String(why))
}

// Browsers sometimes lose a file on its way, for example when Windows has no more room for connections. So it is asked for again, for
// about two seconds.
const MOST_TRIES = 5, PAUSE = 200
async function fetched(path, came = () => {}) {
  for (let tries = 1; ; tries++) {
    let size = 0
    try { return await brought(path, n => { size += n; came(n) }) } catch (e) {
      // Anything else is an answer, which would be the same again.
      if (!(e instanceof TypeError)) throw e
      if (tries === MOST_TRIES) throw new Error(`${path} could not be loaded. Are you still online?`, { cause: String(e) })
      came(-size)
      await new Promise(done => setTimeout(done, PAUSE * tries))
    }
  }
}

// Brings a file, and says after each part of it how much that was.
async function brought(path, came) {
  const answer = await fetch(path)
  if (!answer.ok) throw new Error(`${path} could not be loaded (${answer.status}).`)
  const parts = []
  let size = 0
  for (const reader = answer.body.getReader(); ;) {
    const { done, value } = await reader.read()
    if (done) break
    parts.push(value)
    size += value.length
    came(value.length)
  }
  const all = new Uint8Array(size)
  size = 0
  for (const part of parts) { all.set(part, size); size += part.length }
  return all
}

// Everything that belongs to the game, as `game.json` lists it. It is all here before the game begins, so that it never has to wait.
async function gathered() {
  const said = await fetched('game.json'), about = JSON.parse(toText(said))
  const whole = about.files.reduce((sum, f) => sum + f.bytes, about.program)
  let here = 0
  const came = n => { here += n; at('#loading').value = here / whole }
  const files = new Map(), left = [...about.files]
  // A browser has only so many ways to a site, and hundreds of questions at once make it lose some.
  const some = async () => { for (let f; (f = left.shift());) files.set(f.path, await fetched(`files/${f.path.split('/').map(encodeURIComponent).join('/')}`, came)) }
  const [program] = await Promise.all([fetched('game.wasm', came), ...Array.from({ length: 8 }, some)])
  return { about, files, module: await WebAssembly.compile(program) }
}

async function run() {
  const [gpu, { about, files, module }] = await Promise.all([openGpu(), gathered()])
  // The key of a seat belongs to this tab, so that two tabs can be two players.
  const address = roomOf(about), seat = `systole-seat/${address}`
  if (address !== '' && about.room) { about.room.address = address; about.room.key = sessionStorage.getItem(seat) ?? '' }
  gpu.device.addEventListener('uncapturederror', e => stop(e.error))
  gpu.device.lost.then(why => { if (why.reason !== 'destroyed') stop(`The browser lost the graphics card. Load the page again to play. (${why.message})`) })

  // Pictures and models go to the program when it needs them, and sounds to the worker that reads them.
  const assets = new Map(), sounds = new Map()
  for (const [path, data] of files) if (path.startsWith('assets/')) (/\.(wav|ogg)$/.test(path) ? sounds : assets).set(path.slice(7), data)
  const kept = new Kept(about.name, about.build), text = (from, n) => screen.program.text(from, n)
  let answer, wish = '', line
  screen = await openScreen({
    gpu, module, sounds, canvas: at('canvas'), hint: at('#hint'),
    imports: {
      systole_say: (from, n) => stop(text(from, n)),
      systole_log: (from, n) => console.log(text(from, n)),
      systole_wish: (from, n) => { wish = text(from, n) },
      systole_tell: (from, n) => line?.tell(text(from, n)),
      systole_seat: (from, n) => sessionStorage.setItem(seat, text(from, n)),
      systole_find(from, n) {
        const name = text(from, n), own = kept.get(name)
        answer = own === undefined ? files.get(name.replace(/^files\//, '')) : toBytes(own)
        return answer?.length ?? -1
      },
      systole_keep: (name, n, from, m) => kept.set(text(name, n), text(from, m)),
      systole_have_checked(from, n) { screen.program.call('systole_check', undefined, [screen.program.bytes(from, n).slice()]); return answer.length },
      systole_checked(from, n) { answer = screen.program.bytes(from, n).slice() },
      systole_take_answer: (to, n) => screen.program.bytes(to, n).set(answer),
    },
  })
  const { program, viewer } = screen
  const page = program.exports.systole_open()
  const guarded = what => { try { return what() } catch (e) { stop(program.explained(e)); return undefined } }
  if (!guarded(() => program.call('systole_start', page, [toBytes(JSON.stringify(about))]))) return
  if (address !== '') line = new Line(address, {
    open: () => guarded(() => program.exports.systole_line(page, 1)),
    hear: words => guarded(() => program.call('systole_line_says', page, [toBytes(words)])),
    lost: () => !over && guarded(() => program.exports.systole_line(page, 0)) === 1,
  })

  let before
  const play = now => program.call('systole_play', page, [toBytes(JSON.stringify(screen.beat()))], viewer, (now - (before ?? now)) / 1000)
  const frame = now => {
    if (over) return
    guarded(() => {
      screen.fit()
      if (play(now)) {
        screen.turn(true)
        for (let names; (names = screen.missing()).length > 0;) for (const name of names) screen.bring(name, assets.get(name))
      }
      if (!over) screen.paint()
    })
    at('#loading').hidden = true
    before = now
    if (wish === 'full-screen') screen.fullScreen()
    if (wish === 'close') finish('The game is over. Load the page again to play.')
    wish = ''
    if (!over) requestAnimationFrame(frame)
  }
  requestAnimationFrame(frame)
  // Browsers ask for no pictures of a page that nobody sees. The others in a room still see its player, so the game goes on there.
  if (line) setInterval(() => { if (document.hidden && !over) { const now = performance.now(); guarded(() => play(now)); before = now } }, 500)
}

run().catch(stop)
