import type { Me } from '~/types'

// Who is signed in, shared by every page. The proof of sign-in is an HttpOnly cookie the page cannot read;
// this only keeps the username and Game ID for showing in the header.
export function useSession() {
  const me = useState<Me | null>('me', () => null)
  const { call } = useApi()

  async function load(): Promise<Me | null> {
    try {
      me.value = await call<Me>('me')
    } catch {
      me.value = null
    }
    return me.value
  }

  async function signIn(email: string, password: string) {
    me.value = await call<Me>('auth/login', { method: 'POST', body: { email, password } })
  }

  async function register(form: { email: string; username: string; password: string; password_again: string }) {
    await call('auth/register', { method: 'POST', body: form })
    await signIn(form.email, form.password)
  }

  async function signOut() {
    await call('auth/logout', { method: 'POST' }).catch(() => undefined)
    me.value = null
    await navigateTo('/login')
  }

  return { me, load, signIn, register, signOut }
}
