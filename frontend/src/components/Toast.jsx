import { useEffect, useRef, useState } from 'react'
import { ToastBox } from './ToastBox'

// 20 Oct (her guide on pop-ups: "if it can be undone, don't ask first: do it and offer Undo"): a short message at the
// bottom of the screen, same look as the employer's status-change toast. Closes itself after 6 s; Undo runs the
// given function. Use: const toast = useToast(); toast.show('Recorded', undoFn); ... {toast.ui}
export function useToast() {
  const [t, setT] = useState(null)
  const timer = useRef(null)
  useEffect(() => () => clearTimeout(timer.current), [])
  const show = (text, undo = null, error = false) => {
    clearTimeout(timer.current)
    setT({ text, undo, error })
    timer.current = setTimeout(() => setT(null), 6000)
  }
  const ui = t && <ToastBox text={t.text} error={t.error} onUndo={t.undo && (() => { setT(null); t.undo() })} onClose={() => setT(null)} />
  return { show, ui }
}
