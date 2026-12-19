import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '../index.css'
import BookScoutCaseStudy from './BookScoutCaseStudy.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BookScoutCaseStudy />
  </StrictMode>,
)
