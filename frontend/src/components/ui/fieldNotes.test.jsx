import { describe, expect, it } from 'vitest'
import { render } from '@testing-library/react'
import { FieldNote } from './FieldNote'
import { focusFirst, noteProps } from './fieldNotes'

// 4 Dec (audit): the per-box message helpers used by every form
describe('field notes', () => {
  it('noteProps marks the box and links its note only when there is one', () => {
    expect(noteProps('a-note', 'Type your name')).toEqual({ 'aria-invalid': true, 'aria-describedby': 'a-note' })
    expect(noteProps('a-note', '')).toEqual({})
    expect(noteProps('a-note', undefined)).toEqual({})
  })
  it('FieldNote shows the message with its id, and nothing for empty, space-only or non-text values', () => {
    const { container, rerender } = render(<FieldNote id="x-note" text="Use the full address" />)
    expect(container.querySelector('#x-note').textContent).toBe('Use the full address')
    for (const text of ['', ' ', false, null]) { rerender(<FieldNote id="x-note" text={text} />); expect(container.innerHTML).toBe('') }
  })
  it('focusFirst puts the cursor in the first box, in screen order, that has a note', () => {
    render(<><input id="one" /><input id="two" /><input id="three" /></>)
    focusFirst({ three: 'x', two: 'y' }, ['one', 'two', 'three'])
    expect(document.activeElement.id).toBe('two')
  })
})
