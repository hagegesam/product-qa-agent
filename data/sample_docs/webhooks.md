# Webhooks

Nexus API webhooks let you receive real-time notifications when events occur in your workspace. Instead of polling the API, webhooks push data to your endpoint as events happen.

## Setting Up Webhooks

### Via CLI

```bash
nexus webhooks create \
    --url "https://yourapp.com/webhooks/nexus" \
    --events "api.deployed,api.error_spike,key.rotated" \
    --secret "whsec_your_signing_secret"
```

### Via API

```python
import httpx

response = httpx.post(
    "https://api.nexusapi.io/v1/webhooks",
    headers={"Authorization": "Bearer nxs_live_abc123"},
    json={
        "url": "https://yourapp.com/webhooks/nexus",
        "events": [
            "api.deployed",
            "api.error_spike",
            "api.version_deprecated",
            "key.created",
            "key.rotated",
            "key.expired",
        ],
        "secret": "whsec_your_signing_secret",
        "metadata": {"environment": "production"},
    },
)
webhook = response.json()
print(f"Webhook ID: {webhook['id']}")
```

## Available Events

### API Events

| Event | Trigger |
|-------|---------|
| `api.created` | New API created in workspace |
| `api.deployed` | API version deployed to any environment |
| `api.deployment_failed` | Deployment failed |
| `api.version_deprecated` | API version marked as deprecated |
| `api.error_spike` | Error rate exceeds threshold (default: 5% over 5 minutes) |
| `api.latency_spike` | P95 latency exceeds threshold (default: 2x baseline) |

### Key Events

| Event | Trigger |
|-------|---------|
| `key.created` | New API key created |
| `key.rotated` | API key rotated |
| `key.expired` | API key expired |
| `key.revoked` | API key manually revoked |

### Usage Events

| Event | Trigger |
|-------|---------|
| `usage.quota_warning` | Daily quota reaches 80% |
| `usage.quota_exceeded` | Daily quota exhausted |
| `usage.spike` | Traffic spike detected (3x normal volume) |

## Webhook Payload Format

All webhook payloads follow a consistent structure:

```json
{
    "id": "evt_abc123def456",
    "type": "api.deployed",
    "created_at": "2025-01-15T10:30:00Z",
    "workspace_id": "ws_xyz789",
    "data": {
        "api_id": "api_myservice",
        "api_name": "user-service",
        "version": "2.1.0",
        "environment": "production",
        "deployed_by": "user@company.com",
        "previous_version": "2.0.3"
    }
}
```

## Signature Verification

Every webhook request includes a signature in the `X-Nexus-Signature` header. Always verify this signature to ensure the webhook came from Nexus.

The signature is an HMAC-SHA256 hex digest of the raw request body using your webhook secret.

### Python Verification

```python
import hmac
import hashlib
from fastapi import Request, HTTPException

async def verify_webhook(request: Request, secret: str) -> dict:
    body = await request.body()
    signature = request.headers.get("X-Nexus-Signature", "")

    expected = hmac.new(
        secret.encode(),
        body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=401, detail="Invalid signature")

    return request.json()
```

## Retry Policy

If your endpoint returns a non-2xx status code or times out (30 second timeout), Nexus will retry the delivery:

| Attempt | Delay |
|---------|-------|
| 1st retry | 1 minute |
| 2nd retry | 5 minutes |
| 3rd retry | 30 minutes |
| 4th retry | 2 hours |
| 5th retry | 12 hours |

After 5 failed retries, the webhook is marked as failing and you'll receive an email notification. The webhook is automatically disabled after 3 consecutive days of failures.

## Webhook Management

### List Webhooks

```bash
nexus webhooks list
```

### Test a Webhook

Send a test event to verify your endpoint:

```bash
nexus webhooks test --id whk_abc123 --event api.deployed
```

### View Delivery History

```bash
nexus webhooks deliveries --id whk_abc123 --status failed --limit 10
```

### Replay Failed Deliveries

```bash
nexus webhooks replay --id whk_abc123 --from "2025-01-01" --to "2025-01-15"
```

## Best Practices

1. **Always verify signatures.** Never process a webhook without checking the HMAC signature.
2. **Respond quickly.** Return a 200 status within 5 seconds. Process the event asynchronously if needed.
3. **Handle duplicates.** Use the event `id` field for idempotency. Nexus may deliver the same event more than once.
4. **Use HTTPS endpoints.** Nexus only delivers webhooks to HTTPS URLs in production.
5. **Monitor delivery health.** Set up alerts for failed deliveries in the dashboard.
