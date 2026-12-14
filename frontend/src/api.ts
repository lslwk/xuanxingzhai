import axios from 'axios'

export const TOKEN_KEY = 'zhiming_token'
export const api = axios.create({ baseURL: '/api/v1', timeout: 120000 })
let guestPromise: Promise<void> | null = null

export async function ensureGuest(): Promise<void> {
  if (localStorage.getItem(TOKEN_KEY)) return
  if (!guestPromise) {
    guestPromise = api.post('/auth/guest')
      .then(r => save(r.data))
      .catch(() => undefined)
      .finally(() => { guestPromise = null })
  }
  await guestPromise
}

api.interceptors.request.use(cfg => {
  const t = localStorage.getItem(TOKEN_KEY)
  if (t) cfg.headers.Authorization = `Bearer ${t}`
  return cfg
})

type R<T> = { code: number; message: string; data: T }
function unwrap<T>(body: any): T {
  if (body && typeof body === 'object' && 'code' in body && 'data' in body) {
    if (body.code !== 0) { const e: any = new Error(body.message || '请求失败'); e.code = body.code; throw e }
    return body.data as T
  }
  return body as T
}

export async function call<T>(method: 'get' | 'post' | 'put' | 'delete', path: string, data?: unknown): Promise<T> {
  if (!path.startsWith('/auth/')) await ensureGuest()
  try {
    return unwrap<T>((await api.request({ method, url: path, data })).data)
  } catch (e: any) {
    if (e?.response?.status === 401 && !path.startsWith('/auth/')) {
      localStorage.removeItem(TOKEN_KEY)
      await ensureGuest()
      return unwrap<T>((await api.request({ method, url: path, data })).data)
    }
    const err: any = e?.response?.data ? new Error(e.response.data.message || '请求失败') : e
    err.status = e?.response?.status
    throw err
  }
}

export const $ = {
  get: <T>(p: string) => call<T>('get', p),
  post: <T>(p: string, d?: any) => call<T>('post', p, d),
  put: <T>(p: string, d?: any) => call<T>('put', p, d),
}

export function isGuest(): boolean {
  try {
    const t = localStorage.getItem(TOKEN_KEY)
    if (!t) return false
    return JSON.parse(atob(t.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))).guest === true
  } catch { return false }
}

export function isLoggedIn() { return Boolean(localStorage.getItem(TOKEN_KEY)) }

export function save(data: { access_token: string; refresh_token: string }) {
  localStorage.setItem(TOKEN_KEY, data.access_token)
  localStorage.setItem('zhiming_refresh', data.refresh_token)
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem('zhiming_refresh')
}