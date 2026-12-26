import { StrictMode, useCallback, useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, clearStoredToken, getCurrentUser, getStoredToken, signIn, type CurrentUser } from './auth'
import { Workspace } from './workspace'
import './styles.css'

function App() {
  const location = useLocation()
  const navigate = useNavigate()
  const [user, setUser] = useState<CurrentUser | null>(null)
  const [checkingSession, setCheckingSession] = useState(true)
  const [sessionUnavailable, setSessionUnavailable] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const checkSession = useCallback(async () => {
    const token = getStoredToken()
    if (!token) {
      setUser(null)
      setSessionUnavailable(false)
      setCheckingSession(false)
      return
    }

    setCheckingSession(true)
    setSessionUnavailable(false)
    try {
      setUser(await getCurrentUser(token))
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        clearStoredToken()
        setUser(null)
      } else {
        setSessionUnavailable(true)
      }
    } finally {
      setCheckingSession(false)
    }
  }, [])

  useEffect(() => {
    void checkSession()
  }, [checkSession])

  useEffect(() => {
    if (checkingSession || sessionUnavailable) return
    if (user && location.pathname === '/login') navigate('/', { replace: true })
    if (!user && location.pathname !== '/login') navigate('/login', { replace: true })
  }, [checkingSession, location.pathname, navigate, sessionUnavailable, user])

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

  if (sessionUnavailable) {
    return (
      <main className="grid min-h-screen place-items-center bg-slate-50 px-6 py-12 text-slate-900">
        <section className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
          <Brand />
          <h1 className="mt-10 text-2xl font-semibold tracking-tight">Can’t verify your session</h1>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            The backend did not confirm your saved login. Your session is still saved; check that the backend is running and try again.
          </p>
          <button
            className="mt-7 w-full rounded-lg bg-teal-700 px-4 py-3 text-sm font-semibold text-white transition hover:bg-teal-800 focus:outline-none focus:ring-4 focus:ring-teal-200"
            onClick={() => void checkSession()}
            type="button"
          >
            Try again
          </button>
        </section>
      </main>
    )
  }

  if (user) return <Workspace user={user} onLogout={handleSignOut} />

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
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
