# Getting Started with Nexus API

Nexus API is a unified API management platform that lets you design, deploy, and monitor APIs at scale. Whether you're building internal microservices or public-facing developer APIs, Nexus provides the tooling you need.

## Quick Start

### 1. Create an Account

Sign up at [dashboard.nexusapi.io](https://dashboard.nexusapi.io) and create your first workspace. Each workspace is an isolated environment with its own API keys, rate limits, and analytics.

### 2. Install the CLI

```bash
npm install -g @nexusapi/cli

# Verify installation
nexus --version
```

### 3. Authenticate

```bash
nexus auth login
# Opens browser for OAuth flow
# Alternatively, use an API key:
nexus auth login --api-key YOUR_API_KEY
```

### 4. Create Your First API

```bash
nexus api create --name "my-first-api" --runtime node18
```

This scaffolds a new API project with:
- An OpenAPI 3.1 spec file
- A starter route handler
- Test suite boilerplate
- CI/CD pipeline config

### 5. Deploy

```bash
nexus deploy --env staging
```

Your API will be live at `https://your-workspace.nexusapi.io/my-first-api/v1`.

## Core Concepts

### Workspaces

A workspace is the top-level organizational unit. Teams typically create one workspace per product or business unit. Workspaces contain:
- APIs and their versions
- API keys and access policies
- Usage analytics and logs
- Team member permissions

### Environments

Each workspace has three default environments:
- **Development**: For local testing. No rate limits applied.
- **Staging**: Pre-production. Mirrors production rate limits at 10% scale.
- **Production**: Live traffic. Full rate limits and monitoring enabled.

You can create custom environments for QA, load testing, or canary deployments.

### API Versions

Nexus enforces semantic versioning for all APIs. When you deploy a breaking change, you must increment the major version. Non-breaking additions increment the minor version automatically.

```bash
# Deploy a new major version
nexus deploy --env production --major

# Current: v1.3.2 → Becomes: v2.0.0
```

Previous versions remain accessible for the deprecation window (default: 90 days).

## SDKs

Official SDKs are available for:
- **Python**: `pip install nexusapi`
- **JavaScript/TypeScript**: `npm install @nexusapi/sdk`
- **Go**: `go get github.com/nexusapi/go-sdk`
- **Java**: Available via Maven Central

### Python SDK Example

```python
from nexusapi import NexusClient

client = NexusClient(api_key="nxs_live_abc123")

# List all APIs in your workspace
apis = client.apis.list()
for api in apis:
    print(f"{api.name} - {api.current_version} - {api.status}")

# Call an API endpoint
response = client.call(
    api="user-service",
    method="GET",
    path="/users/123",
)
print(response.json())
```

## System Requirements

- Node.js 18+ (for CLI)
- Python 3.10+ (for Python SDK)
- Docker (optional, for local emulation)

## Support

- Documentation: [docs.nexusapi.io](https://docs.nexusapi.io)
- Community Slack: [nexusapi.slack.com](https://nexusapi.slack.com)
- Email: support@nexusapi.io
- Status page: [status.nexusapi.io](https://status.nexusapi.io)
