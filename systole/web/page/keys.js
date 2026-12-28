// What keys are called in project.json.

// Those whose place on the keyboard says it. Letters and digits aren't here.
const KEYS = {
  Escape: 'escape', Enter: 'enter', NumpadEnter: 'enter', Space: 'space', Tab: 'tab', Backspace: 'backspace', ArrowLeft: 'left', ArrowRight: 'right',
  ArrowUp: 'up', ArrowDown: 'down', ShiftLeft: 'shift', ShiftRight: 'shift', ControlLeft: 'control', ControlRight: 'control', AltLeft: 'alt',
  AltRight: 'alt', Comma: ',', Period: '.', NumpadDecimal: '.', Slash: '/', NumpadDivide: '/', Minus: '-', NumpadSubtract: '-', Equal: '=',
  Semicolon: ';', Quote: "'", BracketLeft: '[', BracketRight: ']', Backslash: '\\', Backquote: '`',
  Home: 'home', End: 'end', PageUp: 'page_up', PageDown: 'page_down', Insert: 'insert', Delete: 'delete',
}

export function isFunctionKey(name) { return /^f([1-9]|1[0-2])$/i.test(name) }

// A letter is the one that the key writes. On a keyboard that writes others, as a Cyrillic one, it is the one in its place.
export function keyName(e) {
  if (/^[a-z]$/i.test(e.key)) return e.key.toLowerCase()
  if (/^Key[A-Z]$/.test(e.code)) return e.code[3].toLowerCase()
  if (/^Digit[0-9]$/.test(e.code)) return e.code[5]
  if (isFunctionKey(e.code)) return e.code.toLowerCase()
  return KEYS[e.code] ?? ''
}
