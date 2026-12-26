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

type ErrorBody = {
  detail?: unknown
}

const apiBase = '/api'
const tokenKey = 'cost-runner.access-token'

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
    this.name = 'ApiError'
  }
}

export function getStoredToken() {
  return window.localStorage.getItem(tokenKey)
}

export function clearStoredToken() {
  window.localStorage.removeItem(tokenKey)
}

async function errorMessage(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as ErrorBody
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) return 'Please check the values you entered.'
  } catch {
    // Use the status-based message below when the reply has no JSON body.
  }
  return `Request failed (${response.status})`
}

async function apiError(response: Response) {
  return new ApiError(await errorMessage(response), response.status)
}

export async function getCurrentUser(token: string): Promise<CurrentUser> {
  const response = await fetch(`${apiBase}/auth/me`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  if (!response.ok) throw await apiError(response)
  return (await response.json()) as CurrentUser
}

export async function signIn(email: string, password: string): Promise<CurrentUser> {
  const form = new URLSearchParams({ username: email, password })
  const response = await fetch(`${apiBase}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form,
  })
  if (!response.ok) throw await apiError(response)

  const result = (await response.json()) as LoginReply
  window.localStorage.setItem(tokenKey, result.access_token)
  try {
    return await getCurrentUser(result.access_token)
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) clearStoredToken()
    throw error
  }
}

export type StaffAccountInput = {
  name: string
  email: string
  phone?: string
  password: string
  role: string
}

export async function createStaffAccount(data: StaffAccountInput): Promise<CurrentUser> {
  const token = getStoredToken()
  if (!token) throw new Error('Your session ended. Please sign in again.')

  const response = await fetch(`${apiBase}/users`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ ...data, phone: data.phone || null }),
  })
  if (!response.ok) throw await apiError(response)
  return (await response.json()) as CurrentUser
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  if (!token) throw new Error('Your session ended. Please sign in again.')
  const headers = new Headers(init.headers)
  headers.set('Authorization', `Bearer ${token}`)
  if (init.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
  const response = await fetch(`${apiBase}${path}`, { ...init, headers })
  if (!response.ok) throw await apiError(response)
  return (await response.json()) as T
}
