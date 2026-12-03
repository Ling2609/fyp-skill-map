// helpers for FieldNote.jsx (4 Dec)
// props for a box: red edge + the note read out with the label (aria-describedby)
export const noteProps = (id, text) => (text ? { 'aria-invalid': true, 'aria-describedby': id } : {})

// first box with a note gets the cursor; `order` is the ids in screen order
export function focusFirst(notes, order) {
  const first = order.find(id => notes[id])
  if (first) document.getElementById(first)?.focus()
}
