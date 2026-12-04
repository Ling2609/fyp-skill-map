import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import App from './App.jsx'
import './index.css'
import { startScrollFade } from './scrollFade'
import { startKeepInView } from './keepInView'
import { startKeyboardWatch } from './keyboardWatch'
import { startDimBehind } from './dimBehind'
import { startModalFocus } from './modalFocus'
import { startPageTitles } from './pageTitle'

startScrollFade()
startKeepInView()
startKeyboardWatch()
startDimBehind()
startModalFocus()

const router = createBrowserRouter([{
  path: '*',
  element: <AuthProvider><App /></AuthProvider>,
}])
startPageTitles(router)

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
)
