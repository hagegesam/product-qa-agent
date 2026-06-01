# Error Codes

Nexus API uses standard HTTP status codes combined with detailed error objects. Every error response follows a consistent format to make debugging straightforward.

## Error Response Format

```json
{
    "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "API 'user-service' not found in workspace 'ws_abc123'.",
        "type": "not_found",
        "request_id": "req_abc123def456",
        "docs_url": "https://docs.nexusapi.io/errors/RESOURCE_NOT_FOUND"
    }
}
```

Every error includes a `request_id` that you can reference when contacting support.

## HTTP Status Codes

### 4xx Client Errors

| Status | Code | Description |
|--------|------|-------------|
| 400 | `INVALID_REQUEST` | Request body or parameters are malformed |
| 400 | `VALIDATION_ERROR` | One or more fields failed validation |
| 401 | `UNAUTHORIZED` | Missing or invalid authentication credentials |
| 401 | `TOKEN_EXPIRED` | OAuth access token has expired |
| 403 | `FORBIDDEN` | Valid credentials but insufficient permissions |
| 403 | `SCOPE_INSUFFICIENT` | Token lacks the required scope |
| 404 | `RESOURCE_NOT_FOUND` | The requested resource does not exist |
| 404 | `VERSION_NOT_FOUND` | The specified API version does not exist |
| 405 | `METHOD_NOT_ALLOWED` | HTTP method not supported for this endpoint |
| 409 | `CONFLICT` | Resource already exists or version conflict |
| 409 | `DEPLOYMENT_IN_PROGRESS` | Another deployment is already running |
| 422 | `UNPROCESSABLE_ENTITY` | Request is valid JSON but semantically incorrect |
| 429 | `RATE_LIMIT_EXCEEDED` | Too many requests — see Rate Limits documentation |

### 5xx Server Errors

| Status | Code | Description |
|--------|------|-------------|
| 500 | `INTERNAL_ERROR` | Unexpected server error |
| 502 | `UPSTREAM_ERROR` | Error from an upstream service |
| 503 | `SERVICE_UNAVAILABLE` | Service temporarily unavailable (maintenance) |
| 504 | `GATEWAY_TIMEOUT` | Upstream service did not respond in time |

## Validation Errors

Validation errors include a `details` array with per-field errors:

```json
{
    "error": {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed.",
        "type": "validation",
        "request_id": "req_xyz789",
        "details": [
            {
                "field": "name",
                "message": "API name must be between 3 and 64 characters.",
                "constraint": "length",
                "min": 3,
                "max": 64,
                "actual": 2
            },
            {
                "field": "runtime",
                "message": "Invalid runtime. Must be one of: node18, node20, python311, python312, go121.",
                "constraint": "enum",
                "allowed_values": ["node18", "node20", "python311", "python312", "go121"]
            }
        ]
    }
}
```

## Common Error Scenarios

### Invalid API Key

```
HTTP 401
{
    "error": {
        "code": "UNAUTHORIZED",
        "message": "The provided API key is invalid or has been revoked.",
        "type": "authentication"
    }
}
```

**Fix**: Check that your API key is correct and hasn't expired. You can view active keys in the dashboard.

### Insufficient Scopes

```
HTTP 403
{
    "error": {
        "code": "SCOPE_INSUFFICIENT",
        "message": "This action requires the 'apis:deploy' scope. Your token has: ['apis:read', 'apis:write'].",
        "type": "authorization",
        "required_scope": "apis:deploy",
        "current_scopes": ["apis:read", "apis:write"]
    }
}
```

**Fix**: Create a new API key or OAuth token with the required scopes.

### Deployment Conflict

```
HTTP 409
{
    "error": {
        "code": "DEPLOYMENT_IN_PROGRESS",
        "message": "A deployment for 'user-service' is already in progress (deploy_abc123). Please wait for it to complete.",
        "type": "conflict",
        "active_deployment_id": "deploy_abc123",
        "started_at": "2025-01-15T10:30:00Z"
    }
}
```

**Fix**: Wait for the current deployment to complete, or cancel it with `nexus deploy cancel --id deploy_abc123`.

## Error Handling Best Practices

1. **Always check the `code` field**, not just the HTTP status. Multiple error types can share the same status code.
2. **Log the `request_id`** from every error. Support can trace the full request lifecycle with this ID.
3. **Implement retry logic** for 5xx errors and 429 responses. Use the `Retry-After` header when available.
4. **Don't retry 4xx errors** (except 429). These indicate a problem with the request itself.
5. **Use the `docs_url`** field to find detailed troubleshooting guides for specific errors.

### Python Error Handling Example

```python
import httpx

def call_nexus_api(path: str, api_key: str) -> dict:
    response = httpx.get(
        f"https://api.nexusapi.io/v1{path}",
        headers={"Authorization": f"Bearer {api_key}"},
    )

    if response.status_code == 200:
        return response.json()

    error = response.json()["error"]

    match error["code"]:
        case "RATE_LIMIT_EXCEEDED":
            retry_after = error.get("retry_after_seconds", 1)
            raise RateLimitError(retry_after=retry_after)
        case "UNAUTHORIZED" | "TOKEN_EXPIRED":
            raise AuthError(error["message"])
        case "RESOURCE_NOT_FOUND":
            raise NotFoundError(error["message"])
        case _:
            raise NexusAPIError(
                code=error["code"],
                message=error["message"],
                request_id=error.get("request_id"),
            )
```
