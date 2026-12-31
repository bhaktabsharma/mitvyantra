/// <reference types="vite/client" />
import { createRoot } from 'react-dom/client'
import PlanScreen from './Plan'
import './styles.css'

createRoot(document.getElementById('root')!).render(<PlanScreen />)
