// What a game remembers for its player and the files that it saves, kept in this browser for the next visit.
export class Kept {
  // What the browser doesn't want to keep is here until the page is closed.
  here = new Map()

  // `name` keeps games of the same site apart. Files belong to one `build` of the game: a newer one comes with its own.
  constructor(name, build) {
    this.place = `systole/${encodeURIComponent(name)}/`
    this.build = build
    this.try(() => {
      const files = `${this.place}files/`, ours = this.key('files/')
      for (const key of Object.keys(localStorage)) if (key.startsWith(files) && !key.startsWith(ours)) localStorage.removeItem(key)
    })
  }

  key(name) { return this.place + (name.startsWith('files/') ? name.replace('/', `/${this.build}/`) : name) }

  // Browsers may refuse to keep anything at all, or be full.
  try(what) {
    try { return what() } catch (e) { console.warn(`This browser forgets the game when the page is closed: ${e.message}`); return undefined }
  }

  get(name) { return this.here.get(name) ?? this.try(() => localStorage.getItem(this.key(name))) ?? undefined }

  set(name, text) {
    this.here.set(name, text)
    this.try(() => { localStorage.setItem(this.key(name), text); this.here.delete(name) })
  }
}
