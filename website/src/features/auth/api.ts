import { apiFetch } from "../../shared/api/client"
import { setToken } from "../../shared/api/token"

type TokenResponse = { access_token: string, token_type: string}

export async function login(email: string, password: string): Promise<void> {
  const data = await apiFetch<TokenResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  setToken(data.access_token)
}

export async function register(email: string, password: string): Promise<void> {
  await apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password })
  })
}
