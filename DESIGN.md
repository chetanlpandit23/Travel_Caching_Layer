# System Design: Travel Caching Layer

## Results
- BEFORE (No Cache): 3.67s | 18.4ms | 54.5 req/s
- AFTER (With Cache): 2.80s | 14.0ms | 71.5 req/s
- Invalidation: Event-driven DEL on booking writes + TTL safety net
- Retry Safety: Idempotency-Key header + Redis lock + DB unique constraint
