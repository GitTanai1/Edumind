import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { ClerkProvider } from '@clerk/clerk-react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import App from './App.jsx'
const key = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY
if (!key) throw new Error('VITE_CLERK_PUBLISHABLE_KEY is required.')
createRoot(document.getElementById('root')).render(<StrictMode><ClerkProvider publishableKey={key}><QueryClientProvider client={new QueryClient()}><App /></QueryClientProvider></ClerkProvider></StrictMode>)
