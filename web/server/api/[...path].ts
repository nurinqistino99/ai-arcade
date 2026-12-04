// Every /api/... call from the browser comes here and is passed on to the gateway.
// The browser never talks to the gateway or a game directly, and never sees a secret.
import {
  appendResponseHeader, defineEventHandler, getRequestHeader, getRequestIP, getRouterParam,
  readRawBody, setResponseHeader, setResponseStatus,
} from 'h3'
import { allowedPath, clientIp, pageCookie } from '../utils/forwarding'

const SEND_ON = ['content-type', 'cookie', 'accept']
const SEND_BACK = ['content-type', 'cache-control', 'retry-after']
const TIMEOUT_MS = 120_000

function problem(event: any, status: number, code: string, message: string) {
  setResponseStatus(event, status)
  setResponseHeader(event, 'cache-control', 'no-store')
  return { code, message }
}

export default defineEventHandler(async (event) => {
  const path = getRouterParam(event, 'path') ?? ''
  if (!allowedPath(path)) return problem(event, 404, 'not_found', 'There is no such page.')

  const headers: Record<string, string> = {}
  for (const name of SEND_ON) {
    const value = getRequestHeader(event, name)
    if (value) headers[name] = value
  }
  // Only this one is set by us; anything the browser typed into X-Forwarded-For is not passed on.
  headers['x-forwarded-for'] = clientIp(getRequestIP(event), getRequestHeader(event, 'x-forwarded-for'))

  const method = event.method
  const body = method === 'GET' || method === 'HEAD' ? undefined : await readRawBody(event, false)
  const { gatewayUrl } = useRuntimeConfig(event)

  let answer: Response
  try {
    // No query string is passed on: nothing the gateway needs travels in an address.
    answer = await fetch(new URL('/' + path, gatewayUrl), {
      method, headers, body, redirect: 'manual', signal: AbortSignal.timeout(TIMEOUT_MS),
    })
  } catch {
    return problem(event, 503, 'gateway_unavailable', 'The arcade is not running right now. Please try again soon.')
  }

  setResponseStatus(event, answer.status)
  for (const name of SEND_BACK) {
    const value = answer.headers.get(name)
    if (value) setResponseHeader(event, name, value)
  }
  for (const cookie of answer.headers.getSetCookie()) appendResponseHeader(event, 'set-cookie', pageCookie(cookie))
  return answer.body // passed on as a stream, so a suspect's answer still arrives word by word
})
