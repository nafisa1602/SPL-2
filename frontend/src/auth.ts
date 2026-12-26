export type CurrentUser = {
  id: number
  name: string
  email: string
  role: string
  is_active: boolean
}

type LoginReply = {
  access_token: string
  token_type: 'bearer'
}

const tokenKey = 'cost-runner.access-token'

export function getStoredToken() {
  return window.localStorage.getItem(tokenKey)
}

export function clearStoredToken() {
  window.localStorage.removeItem(tokenKey)
}

async function errorMessage(response: Response) {
  try {
    const body = (await response.json()) as { detail?: string }
    if (body.detail) return body.detail
  } catch {
    // Use the status-based message below when the reply has no JSON body.
  }
  return `Request failed (${response.status})`
}

export async function getCurrentUser(token: string): Promise<CurrentUser> {
  const response = await fetch('/auth/me', {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) throw new Error(await errorMessage(response))
  return (await response.json()) as CurrentUser
}

export async function signIn(email: string, password: string): Promise<CurrentUser> {
  const form = new URLSearchParams({ username: email, password })
  const response = await fetch('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  })
  if (!response.ok) throw new Error(await errorMessage(response))

  const result = (await response.json()) as LoginReply
  window.localStorage.setItem(tokenKey, result.access_token)
  try {
    return await getCurrentUser(result.access_token)
  } catch (error) {
    clearStoredToken()
    throw error
  }
}
