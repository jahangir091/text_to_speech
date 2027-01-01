import type { ProblemDetails } from './types'

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId?: string
  readonly retryAfter?: number

  constructor(problem: ProblemDetails, retryAfter?: number) {
    super(problem.detail || problem.title || 'Request failed')
    this.name = 'ApiError'
    this.status = problem.status ?? 0
    this.code = problem.code ?? `http_${this.status}`
    this.requestId = problem.request_id
    this.retryAfter = retryAfter
  }
}

export function userMessage(err: unknown): string {
  if (!(err instanceof ApiError)) {
    return err instanceof Error ? err.message : 'Something went wrong'
  }
  switch (err.code) {
    case 'unauthorized':
      return 'Invalid API key. Check KOKORO_API_KEY in your .env.local for the dev proxy.'
    case 'text_too_long':
    case 'body_too_large':
      return err.message
    case 'rate_limited':
      return err.retryAfter
        ? `Rate limited. Try again in ${err.retryAfter}s.`
        : 'Rate limited. Please wait and try again.'
    case 'not_ready':
    case 'queue_full':
    case 'not_ready':
      return err.retryAfter
        ? `${err.message} Retry in ${err.retryAfter}s.`
        : err.message
    case 'timestamps_unsupported':
      return 'Word follow-along is only supported for English voices.'
    default:
      return err.message
  }
}

export async function parseErrorResponse(res: Response): Promise<ApiError> {
  const retryAfter = res.headers.get('Retry-After')
  const retry = retryAfter ? parseInt(retryAfter, 10) : undefined
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('problem+json') || ct.includes('application/json')) {
    const body = (await res.json()) as ProblemDetails
    return new ApiError(body, retry)
  }
  return new ApiError({
    status: res.status,
    detail: res.statusText || 'Request failed',
    code: `http_${res.status}`,
  }, retry)
}