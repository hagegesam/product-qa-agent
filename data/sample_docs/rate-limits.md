# Rate Limits

Nexus API enforces rate limits to ensure platform stability and fair usage across all customers. Rate limits are applied per API key and vary by plan.

## Rate Limit Tiers

| Plan | Requests/sec | Requests/day | Burst Limit | Concurrent Connections |
|------|-------------|-------------|-------------|----------------------|
| Free | 10 | 10,000 | 20 | 5 |
| Starter | 50 | 100,000 | 100 | 25 |
| Pro | 200 | 1,000,000 | 500 | 100 |
| Enterprise | Custom | Custom | Custom | Custom |

## How Rate Limits Work

Nexus uses a sliding window algorithm with token bucket burst handling. Here's how it works:

1. **Sliding Window**: Your request count is tracked over a rolling 1-second window. If you exceed your per-second limit, requests are rejected until the window moves forward.

2. **Burst Allowance**: Short bursts above the per-second limit are allowed up to the burst limit. The burst bucket refills at your base rate. For example, on the Pro plan you can briefly handle 500 req/s even though your sustained limit is 200 req/s.

3. **Daily Quota**: Independent of per-second limits, each key has a daily request quota that resets at midnight UTC.

## Rate Limit Headers

Every API response includes rate limit information in the headers:

```
X-RateLimit-Limit: 200
X-RateLimit-Remaining: 187
X-RateLimit-Reset: 1699574400
X-RateLimit-Burst-Remaining: 450
X-RateLimit-Daily-Remaining: 985432
```

| Header | Description |
|--------|-------------|
| `X-RateLimit-Limit` | Your per-second request limit |
| `X-RateLimit-Remaining` | Remaining requests in current window |
| `X-RateLimit-Reset` | Unix timestamp when the window resets |
| `X-RateLimit-Burst-Remaining` | Remaining burst capacity |
| `X-RateLimit-Daily-Remaining` | Remaining daily quota |

## Rate Limit Exceeded Response

When you exceed a rate limit, you'll receive a `429 Too Many Requests` response:

```json
{
    "error": {
        "code": "RATE_LIMIT_EXCEEDED",
        "message": "Rate limit exceeded. Retry after 1.2 seconds.",
        "type": "rate_limit",
        "retry_after_seconds": 1.2,
        "limit_type": "per_second",
        "current_usage": 201,
        "limit": 200
    }
}
```

## Handling Rate Limits

### Retry with Exponential Backoff

```python
import time
import httpx

def call_with_retry(url: str, headers: dict, max_retries: int = 3) -> httpx.Response:
    for attempt in range(max_retries):
        response = httpx.get(url, headers=headers)

        if response.status_code != 429:
            return response

        retry_after = float(
            response.headers.get("Retry-After", 2 ** attempt)
        )
        time.sleep(retry_after)

    raise Exception("Max retries exceeded")
```

### Proactive Rate Limiting

Use the response headers to throttle proactively:

```python
import time
import httpx

def call_with_throttle(url: str, headers: dict) -> httpx.Response:
    response = httpx.get(url, headers=headers)
    remaining = int(response.headers.get("X-RateLimit-Remaining", 1))

    if remaining < 10:
        reset_at = int(response.headers["X-RateLimit-Reset"])
        sleep_time = max(0, reset_at - time.time())
        time.sleep(sleep_time)

    return response
```

## Custom Rate Limits

Enterprise customers can configure custom rate limits per API endpoint:

```bash
nexus ratelimit set \
    --api my-api \
    --endpoint "POST /users" \
    --limit 50 \
    --window 1s \
    --burst 100
```

You can also set rate limits per consumer (identified by API key or OAuth client):

```bash
nexus ratelimit set \
    --api my-api \
    --consumer client_abc123 \
    --limit 100 \
    --window 1s
```

## Rate Limit Monitoring

View real-time rate limit usage in the Nexus dashboard or via the API:

```bash
nexus analytics ratelimits --api my-api --period 1h
```

Set up alerts when consumers approach their limits:

```bash
nexus alerts create \
    --type rate_limit_warning \
    --threshold 80 \
    --channel slack \
    --webhook-url "https://hooks.slack.com/..."
```
