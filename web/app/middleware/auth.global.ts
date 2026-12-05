// For comfort only: send a signed-out player to /login instead of showing empty screens.
// The real protection is the gateway, which refuses every game call without a valid sign-in.
const OPEN_PAGES = ['/login', '/reset-password', '/styleguide', '/privacy', '/terms']

export default defineNuxtRouteMiddleware(async (to) => {
  if (OPEN_PAGES.includes(to.path)) return
  const { me, load } = useSession()
  if (!me.value) await load()
  if (!me.value) return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { next: to.fullPath } })
})
