import { http, HttpResponse } from 'msw'

export const handlers = [
  http.get('/api/health/ready', () => HttpResponse.json({ status: 'ready' })),
  http.get('/api/v1/languages', () =>
    HttpResponse.json([
      {
        code: 'a',
        name: 'American English',
        aliases: ['en-us'],
        available: true,
        supports_timestamps: true,
        unavailable_reason: null,
      },
    ]),
  ),
  http.get('/api/v1/voices', () =>
    HttpResponse.json({
      voices: [
        {
          id: 'af_heart',
          display_name: 'Heart',
          gender: 'female',
          language_code: 'a',
          language_name: 'American English',
        },
      ],
      total: 1,
    }),
  ),
]