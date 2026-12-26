import { StrictMode, useCallback, useEffect, useState, type FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, clearStoredToken, getCurrentUser, getStoredToken, signIn, type CurrentUser } from './auth'
import { ProjectBrand } from './components/ProjectBrand'
import { Workspace } from './workspace'
import './styles.css'
import './styles/meridian-theme.css'
import './styles/meridian-pages.css'
import './styles/meridian-motion.css'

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
      <div className="app-shell">
        <PublicHeader />
        <main className="auth-page">
          <section className="auth-card session-card">
            <ProjectBrand />
            <p className="auth-intro">Checking your session…</p>
          </section>
        </main>
      </div>
    )
  }

  if (sessionUnavailable) {
    return (
      <div className="app-shell">
        <PublicHeader />
        <main className="auth-page">
          <section className="auth-card">
            <span className="ink-stamp ink-stamp--amber">Connection pending</span>
            <h1 className="font-serif auth-title session-title">Can’t verify your session</h1>
            <p className="auth-intro">
              The backend did not confirm your saved login. Your session is still saved; check that the backend is running and try again.
            </p>
            <button className="btn-primary auth-submit" onClick={() => void checkSession()} type="button">
              Try again
            </button>
          </section>
        </main>
      </div>
    )
  }

  if (user) return <Workspace user={user} onLogout={handleSignOut} />

  return (
    <div className="app-shell">
      <PublicHeader />
      <main className="auth-page">
        <section className="auth-card">
          <span className="ink-stamp ink-stamp--teal">Team access</span>
          <h1 className="font-serif auth-title">Sign in to Cost Runner</h1>
          <p className="auth-intro">Use the work email and password provided by your administrator.</p>

          <form className="auth-form" onSubmit={handleSubmit}>
            <div className={`auth-field${message ? ' has-error' : ''}`}>
              <label htmlFor="email">Email address</label>
              <input
                autoComplete="username"
                className="auth-input"
                id="email"
                onChange={(event) => setEmail(event.target.value)}
                placeholder="name@company.com"
                required
                type="email"
                value={email}
              />
            </div>
            <div className={`auth-field${message ? ' has-error' : ''}`}>
              <label htmlFor="password">Password</label>
              <input
                autoComplete="current-password"
                className="auth-input"
                id="password"
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                required
                type="password"
                value={password}
              />
            </div>

            {message && <p aria-live="polite" className="auth-error" role="alert">{message}</p>}

            <button className="btn-primary auth-submit" disabled={submitting} type="submit">
              {submitting ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
          <p className="auth-demo-note">
            New staff accounts are created by an administrator from the Users section.
          </p>
        </section>
      </main>
      <SiteFooter />
    </div>
  )
}

function PublicHeader() {
  return (
    <header className="topbar">
      <div className="topbar-inner public-topbar-inner">
        <ProjectBrand />
        <span className="ink-stamp ink-stamp--teal">Cost office</span>
      </div>
    </header>
  )
}

function SiteFooter() {
  return (
    <footer className="home-footer workspace-footer">
      <div className="home-wrap workspace-footer-inner">
        <span>Cost Runner · SPL-2</span>
        <span>Order costing, on paper and in practice.</span>
      </div>
    </footer>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
)
