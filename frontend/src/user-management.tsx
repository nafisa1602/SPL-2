import { useState, type FormEvent, type ReactNode } from 'react'
import { createStaffAccount } from './auth'

const roles = [
  ['administrator', 'Administrator'],
  ['management', 'Management'],
  ['merchandiser', 'Merchandiser'],
  ['store_officer', 'Store officer'],
  ['production_officer', 'Production officer'],
  ['commercial_officer', 'Commercial officer'],
  ['accountant', 'Accountant'],
]

export function UserManagement() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [phone, setPhone] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('merchandiser')
  const [feedback, setFeedback] = useState<{ kind: 'success' | 'error'; text: string } | null>(null)
  const [saving, setSaving] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFeedback(null)
    setSaving(true)
    try {
      const account = await createStaffAccount({ name: name.trim(), email: email.trim(), phone: phone.trim(), password, role })
      setFeedback({ kind: 'success', text: `Account created for ${account.name} (${account.email}).` })
      setName('')
      setEmail('')
      setPhone('')
      setPassword('')
      setRole('merchandiser')
    } catch (error) {
      setFeedback({ kind: 'error', text: error instanceof Error ? error.message : 'Could not create the account.' })
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="paper-sheet user-admin-panel">
      <header className="user-admin-heading">
        <span className="ink-stamp ink-stamp--teal">Staff register</span>
        <h2 className="font-serif">Create a staff account</h2>
        <p>Add a team member and choose the role that controls their workspace access.</p>
      </header>

      <form className="auth-form user-admin-form" onSubmit={handleSubmit}>
        <Field label="Full name" htmlFor="new-user-name">
          <input
            autoComplete="name"
            className="auth-input"
            id="new-user-name"
            maxLength={120}
            onChange={(event) => setName(event.target.value)}
            required
            value={name}
          />
        </Field>
        <Field label="Work email" htmlFor="new-user-email">
          <input
            autoComplete="email"
            className="auth-input"
            id="new-user-email"
            onChange={(event) => setEmail(event.target.value)}
            required
            type="email"
            value={email}
          />
        </Field>
        <Field label="Phone (optional)" htmlFor="new-user-phone">
          <input
            autoComplete="tel"
            className="auth-input"
            id="new-user-phone"
            maxLength={20}
            onChange={(event) => setPhone(event.target.value)}
            type="tel"
            value={phone}
          />
        </Field>
        <Field label="Role" htmlFor="new-user-role">
          <select className="auth-input" id="new-user-role" onChange={(event) => setRole(event.target.value)} value={role}>
            {roles.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </Field>
        <Field label="Temporary password" htmlFor="new-user-password">
          <input
            autoComplete="new-password"
            className="auth-input"
            id="new-user-password"
            minLength={8}
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
        </Field>

        <div className="user-admin-submit">
          <button className="btn-primary auth-submit" disabled={saving} type="submit">
            {saving ? 'Creating account…' : 'Create account'}
          </button>
        </div>

        {feedback && (
          <p
            aria-live="polite"
            className={`user-admin-feedback${feedback.kind === 'error' ? ' is-error' : ''}`}
            role={feedback.kind === 'error' ? 'alert' : 'status'}
          >
            {feedback.text}
          </p>
        )}
      </form>
      <p className="user-admin-note">
        The account is recorded in the audit trail. Client accounts are created through the client registration flow, which is planned separately.
      </p>
    </section>
  )
}

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: ReactNode }) {
  return (
    <div className="auth-field">
      <label htmlFor={htmlFor}>{label}</label>
      {children}
    </div>
  )
}
