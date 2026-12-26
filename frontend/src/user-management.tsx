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
    <section className="max-w-3xl rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
      <div className="border-b border-slate-100 pb-5">
        <h2 className="text-lg font-semibold">Create a staff account</h2>
        <p className="mt-1 text-sm leading-6 text-slate-600">
          Add a team member and choose the role that controls their workspace access.
        </p>
      </div>

      <form className="mt-6 grid gap-5 sm:grid-cols-2" onSubmit={handleSubmit}>
        <Field label="Full name" htmlFor="new-user-name">
          <input
            autoComplete="name"
            className={inputClass}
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
            className={inputClass}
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
            className={inputClass}
            id="new-user-phone"
            maxLength={20}
            onChange={(event) => setPhone(event.target.value)}
            type="tel"
            value={phone}
          />
        </Field>
        <Field label="Role" htmlFor="new-user-role">
          <select className={inputClass} id="new-user-role" onChange={(event) => setRole(event.target.value)} value={role}>
            {roles.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </Field>
        <Field label="Temporary password" htmlFor="new-user-password">
          <input
            autoComplete="new-password"
            className={inputClass}
            id="new-user-password"
            minLength={8}
            onChange={(event) => setPassword(event.target.value)}
            required
            type="password"
            value={password}
          />
        </Field>

        <div className="flex items-end">
          <button
            className="w-full rounded-lg bg-teal-700 px-4 py-3 text-sm font-semibold text-white transition hover:bg-teal-800 focus:outline-none focus:ring-4 focus:ring-teal-200 disabled:cursor-not-allowed disabled:opacity-60"
            disabled={saving}
            type="submit"
          >
            {saving ? 'Creating account…' : 'Create account'}
          </button>
        </div>

        {feedback && (
          <p
            aria-live="polite"
            className={`rounded-lg px-3.5 py-3 text-sm sm:col-span-2 ${feedback.kind === 'success' ? 'bg-teal-50 text-teal-800' : 'bg-red-50 text-red-700'}`}
            role={feedback.kind === 'error' ? 'alert' : 'status'}
          >
            {feedback.text}
          </p>
        )}
      </form>
      <p className="mt-5 text-xs leading-5 text-slate-500">
        The account is recorded in the audit trail. Client accounts are created through the client registration flow, which is planned separately.
      </p>
    </section>
  )
}

const inputClass = 'w-full rounded-lg border border-slate-300 bg-white px-3.5 py-3 text-sm outline-none transition focus:border-teal-600 focus:ring-4 focus:ring-teal-100'

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: ReactNode }) {
  return (
    <div>
      <label className="mb-2 block text-sm font-medium text-slate-700" htmlFor={htmlFor}>{label}</label>
      {children}
    </div>
  )
}
