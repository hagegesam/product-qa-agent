# Authentication

Nexus API supports multiple authentication mechanisms to fit different use cases. All API calls require authentication — unauthenticated requests receive a `401 Unauthorized` response.

## API Keys

API keys are the simplest way to authenticate. Each workspace can have up to 50 active API keys.

### Key Types

| Type | Prefix | Use Case | Permissions |
|------|--------|----------|-------------|
| Live | `nxs_live_` | Production traffic | Full read/write |
| Test | `nxs_test_` | Development & staging | Read/write, no billing |
| Read-only | `nxs_read_` | Monitoring & analytics | Read only |

### Creating an API Key

```bash
nexus keys create --type live --name "production-backend"
```

Or via the API:

```python
import httpx

response = httpx.post(
    "https://api.nexusapi.io/v1/keys",
    headers={"Authorization": "Bearer nxs_live_abc123"},
    json={
        "name": "production-backend",
        "type": "live",
        "expires_at": "2025-12-31T23:59:59Z",
        "scopes": ["apis:read", "apis:write", "analytics:read"],
    },
)
key = response.json()
print(f"New key: {key['secret']}")  # Only shown once!
```

### Using API Keys

Pass the key in the `Authorization` header:

```bash
curl -H "Authorization: Bearer nxs_live_abc123" \
     https://api.nexusapi.io/v1/apis
```

Or use the `X-API-Key` header:

```bash
curl -H "X-API-Key: nxs_live_abc123" \
     https://api.nexusapi.io/v1/apis
```

### Key Rotation

Nexus supports zero-downtime key rotation. When you rotate a key, the old key remains valid for a grace period (default: 24 hours).

```bash
nexus keys rotate --key-id key_abc123 --grace-period 48h
```

## OAuth 2.0

For user-facing applications, Nexus supports OAuth 2.0 with PKCE.

### Supported Flows

- **Authorization Code + PKCE**: Recommended for web and mobile apps
- **Client Credentials**: For server-to-server communication
- **Device Authorization**: For CLI tools and IoT devices

### Authorization Code Flow

```python
# Step 1: Redirect user to authorization endpoint
auth_url = (
    "https://auth.nexusapi.io/authorize"
    "?client_id=YOUR_CLIENT_ID"
    "&redirect_uri=https://yourapp.com/callback"
    "&response_type=code"
    "&scope=apis:read apis:write"
    "&code_challenge=CHALLENGE"
    "&code_challenge_method=S256"
)

# Step 2: Exchange code for tokens
response = httpx.post(
    "https://auth.nexusapi.io/token",
    data={
        "grant_type": "authorization_code",
        "code": "AUTH_CODE_FROM_CALLBACK",
        "redirect_uri": "https://yourapp.com/callback",
        "client_id": "YOUR_CLIENT_ID",
        "code_verifier": "ORIGINAL_VERIFIER",
    },
)
tokens = response.json()
# tokens = {"access_token": "...", "refresh_token": "...", "expires_in": 3600}
```

### Token Refresh

Access tokens expire after 1 hour. Use the refresh token to obtain new access tokens:

```python
response = httpx.post(
    "https://auth.nexusapi.io/token",
    data={
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
        "client_id": "YOUR_CLIENT_ID",
    },
)
```

## Scopes

Scopes control what an API key or OAuth token can access.

| Scope | Description |
|-------|-------------|
| `apis:read` | List and view API configurations |
| `apis:write` | Create, update, and delete APIs |
| `apis:deploy` | Deploy API versions |
| `analytics:read` | View usage analytics and logs |
| `keys:manage` | Create and rotate API keys |
| `webhooks:manage` | Configure webhook endpoints |
| `billing:read` | View billing and usage data |
| `team:manage` | Manage team members and roles |

## Security Best Practices

1. **Never embed API keys in client-side code.** Use a backend proxy or OAuth for browser apps.
2. **Set expiration dates** on all API keys. Nexus supports automatic expiration.
3. **Use the minimum scopes needed.** Don't grant `apis:write` if you only need `apis:read`.
4. **Enable IP allowlisting** for production keys: `nexus keys update --key-id key_abc --allowed-ips "10.0.0.0/8"`.
5. **Monitor key usage** in the dashboard. Set alerts for unusual patterns.
6. **Rotate keys regularly.** We recommend every 90 days for production keys.
