import { StrictMode, useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { clearStoredToken, getCurrentUser, getStoredToken, signIn, type CurrentUser } from './auth'
import './styles.css'

function App() {
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [checkingSession, setCheckingSession] = useState(true)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let active = true
    const token = getStoredToken()
    if (!token) {
      setCheckingSession(false)
      return () => {
        active = false
      }
    }

    getCurrentUser(token)
      .then((currentUser) => {
        if (active) setUser(currentUser)
      })
      .catch(() => {
        clearStoredToken()
      })
      .finally(() => {
        if (active) setCheckingSession(false)
      })

    return () => {
      active = false
    }
  }, [])

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setMessage('')
    setSubmitting(true)
    try {
      setUser(await signIn(email.trim(), password))
      setPassword('')
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Could not sign in. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  function handleSignOut() {
    clearStoredToken()
    setUser(null)
    setPassword('')
    setMessage('')
  }

  if (checkingSession) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 px-6 text-sm text-slate-600">
        Checking your session…
      </main>
    )
  }

  if (user) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 px-6 py-12 text-slate-900">
        <section className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
          <Brand />
          <div className="mt-10">
            <p className="text-sm font-medium text-teal-700">You’re signed in</p>
            <h1 className="mt-2 text-3xl font-semibold tracking-tight">Welcome, {user.name}</h1>
            <p className="mt-3 text-slate-600">{user.email}</p>
            <p className="mt-1 text-sm text-slate-500">Role: {user.role.replaceAll('_', ' ')}</p>
          </div>
          <button
            className="mt-8 w-full rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus:outline-none focus:ring-4 focus:ring-slate-200"
            onClick={handleSignOut}
            type="button"
          >
            Log out
          </button>
        </section>
      </main>
    )
  }

  return (
    <main className="grid min-h-screen place-items-center bg-slate-50 px-6 py-12 text-slate-900">
      <section className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
        <Brand />
        <div className="mt-10">
          <h1 className="text-3xl font-semibold tracking-tight">Sign in to your account</h1>
          <p className="mt-2 text-sm leading-6 text-slate-600">
            Use the work email and password provided by your administrator.
          </p>
        </div>

        <form className="mt-8 space-y-5" onSubmit={handleSubmit}>
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700" htmlFor="email">
              Email address
            </label>
            <input
              autoComplete="username"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:ring-4 focus:ring-teal-100"
              id="email"
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@company.com"
              required
              type="email"
              value={email}
            />
          </div>
          <div>
            <label className="mb-2 block text-sm font-medium text-slate-700" htmlFor="password">
              Password
            </label>
            <input
              autoComplete="current-password"
              className="w-full rounded-lg border border-slate-300 px-3.5 py-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:ring-4 focus:ring-teal-100"
              id="password"
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              required
              type="password"
              value={password}
            />
          </div>

          {message && (
            <p aria-live="polite" className="rounded-lg bg-red-50 px-3.5 py-3 text-sm text-red-700" role="alert">
              {message}
            </p>
          )}

          <button
            className="w-full rounded-lg bg-teal-700 px-4 py-3 text-sm font-semibold text-white transition hover:bg-teal-800 focus:outline-none focus:ring-4 focus:ring-teal-200 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={submitting}
            type="submit"
          >
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
        <p className="mt-6 text-xs leading-5 text-slate-500">
          If you need access, contact your system administrator.
        </p>
      </section>
    </main>
  )
}

function Brand() {
  return (
    <div>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-teal-700">Cost Runner</p>
      <p className="mt-1 text-sm text-slate-500">Garment costing and order tracking</p>
    </div>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
