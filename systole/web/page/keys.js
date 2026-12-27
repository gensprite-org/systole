// What keys are called in project.json.

// Those whose place on the keyboard says it. Letters and digits aren't here.
const KEYS = {
  Escape: 'escape', Enter: 'enter', NumpadEnter: 'enter', Space: 'space', Tab: 'tab', Backspace: 'backspace', ArrowLeft: 'left', ArrowRight: 'right',
  ArrowUp: 'up', ArrowDown: 'down', ShiftLeft: 'shift', ShiftRight: 'shift', ControlLeft: 'control', ControlRight: 'control', AltLeft: 'alt',
  AltRight: 'alt', Comma: ',', Period: '.', NumpadDecimal: '.', Slash: '/', NumpadDivide: '/', Minus: '-', NumpadSubtract: '-', Equal: '=', F11: 'f11',
}

// A letter is the one that the key writes. On a keyboard that writes others, as a Cyrillic one, it is the one in its place.
export function keyName(e) {
  if (/^[a-z]$/i.test(e.key)) return e.key.toLowerCase()
  if (/^Key[A-Z]$/.test(e.code)) return e.code[3].toLowerCase()
  if (/^Digit[0-9]$/.test(e.code)) return e.code[5]
  return KEYS[e.code] ?? ''
}
