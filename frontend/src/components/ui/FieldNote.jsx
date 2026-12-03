// 4 Dec (her review: "the hint should be put on the input field respectively"): a form's message sits under the box it
// is about, never in one combined line. Forms keep their main button usable; pressing it with something missing shows
// these notes (only then, so an empty form isn't red) and puts the cursor in the first box that needs work, as
// Register does (NN/g, "Error-message guidelines": next to the field, say how to fix it).
export function FieldNote({ id, text }) {
  if (typeof text !== "string" || !text.trim()) return null      // " " = mark the box red, the message is said elsewhere
  return <p id={id} className="m-0 mt-1 text-xs font-medium text-rose-700 [overflow-wrap:anywhere]">{text}</p>
}
