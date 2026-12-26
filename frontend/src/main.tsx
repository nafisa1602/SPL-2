import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles.css'

function App() {
  return (
    <main className="min-h-screen bg-slate-50 px-6 py-16 text-slate-900">
      <section className="mx-auto max-w-3xl rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.18em] text-teal-700">
          Cost Runner
        </p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight">Frontend foundation</h1>
        <p className="mt-3 max-w-xl leading-7 text-slate-600">
          The React, TypeScript, Vite, and Tailwind app is ready for the login and role-based workspace.
        </p>
      </section>
    </main>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
