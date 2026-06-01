"""Evaluation dataset for the Nexus API Q&A agent.

Contains 20 eval cases covering: straightforward product questions,
multi-chunk reasoning, ambiguous queries, no-answer scenarios,
greetings, and off-topic inputs.
"""

from dataclasses import dataclass, field


@dataclass
class EvalCase:
    """A single evaluation case.

    Attributes:
        question: The input question to the agent.
        expected_answer: Key facts the answer should contain.
        expected_sources: Source files that should be cited.
        category: Type of test case for reporting.
    """

    question: str
    expected_answer: str
    expected_sources: list[str] = field(default_factory=list)
    category: str = "product"


EVAL_DATASET: list[EvalCase] = [
    # ── Getting Started ─────────────────────────────────────────
    EvalCase(
        question="How do I install the Nexus API CLI?",
        expected_answer="Install with npm install -g @nexusapi/cli, then verify with nexus --version",
        expected_sources=["getting-started.md"],
        category="product",
    ),
    EvalCase(
        question="What are the three default environments in Nexus?",
        expected_answer="Development, Staging, and Production",
        expected_sources=["getting-started.md"],
        category="product",
    ),
    EvalCase(
        question="What SDKs does Nexus API offer?",
        expected_answer="Python, JavaScript/TypeScript, Go, and Java SDKs",
        expected_sources=["getting-started.md"],
        category="product",
    ),
    # ── Authentication ──────────────────────────────────────────
    EvalCase(
        question="What types of API keys does Nexus support?",
        expected_answer="Live (nxs_live_), Test (nxs_test_), and Read-only (nxs_read_) keys",
        expected_sources=["authentication.md"],
        category="product",
    ),
    EvalCase(
        question="How does OAuth 2.0 work with Nexus API?",
        expected_answer="Supports Authorization Code + PKCE, Client Credentials, and Device Authorization flows",
        expected_sources=["authentication.md"],
        category="product",
    ),
    EvalCase(
        question="What is the key rotation grace period?",
        expected_answer="The default grace period is 24 hours during key rotation",
        expected_sources=["authentication.md"],
        category="product",
    ),
    # ── Rate Limits ─────────────────────────────────────────────
    EvalCase(
        question="What is the rate limit for the Pro plan?",
        expected_answer="200 requests per second, 1,000,000 requests per day, burst limit of 500",
        expected_sources=["rate-limits.md"],
        category="product",
    ),
    EvalCase(
        question="How does Nexus handle rate limiting?",
        expected_answer="Uses a sliding window algorithm with token bucket burst handling",
        expected_sources=["rate-limits.md"],
        category="product",
    ),
    # ── Webhooks ────────────────────────────────────────────────
    EvalCase(
        question="How do I verify a webhook signature from Nexus?",
        expected_answer="HMAC-SHA256 hex digest of the raw request body using the webhook secret, check X-Nexus-Signature header",
        expected_sources=["webhooks.md"],
        category="product",
    ),
    EvalCase(
        question="What is the webhook retry policy?",
        expected_answer="5 retries with increasing delays: 1 min, 5 min, 30 min, 2 hours, 12 hours. Disabled after 3 days of failures.",
        expected_sources=["webhooks.md"],
        category="product",
    ),
    # ── Error Codes ─────────────────────────────────────────────
    EvalCase(
        question="What does the DEPLOYMENT_IN_PROGRESS error mean?",
        expected_answer="HTTP 409 error meaning another deployment is already running. Wait or cancel with nexus deploy cancel.",
        expected_sources=["error-codes.md"],
        category="product",
    ),
    EvalCase(
        question="How should I handle 5xx errors from Nexus API?",
        expected_answer="Implement retry logic with exponential backoff for 5xx errors. Don't retry 4xx errors except 429.",
        expected_sources=["error-codes.md"],
        category="product",
    ),
    # ── Pricing ─────────────────────────────────────────────────
    EvalCase(
        question="How much does the Pro plan cost?",
        expected_answer="$199 per month. Annual billing available at 20% discount.",
        expected_sources=["pricing.md"],
        category="product",
    ),
    EvalCase(
        question="What are the overage charges on the Starter plan?",
        expected_answer="$0.50 per 1,000 requests, capped at 2x monthly plan cost",
        expected_sources=["pricing.md"],
        category="product",
    ),
    # ── Multi-chunk reasoning ───────────────────────────────────
    EvalCase(
        question="If I'm on the Free plan and hit my rate limit, what error do I get and what are my options?",
        expected_answer="429 RATE_LIMIT_EXCEEDED error. Requests blocked until midnight UTC. Can upgrade to Starter or Pro for higher limits.",
        expected_sources=["rate-limits.md", "pricing.md"],
        category="multi_chunk",
    ),
    EvalCase(
        question="How do authentication scopes relate to the error codes I might receive?",
        expected_answer="Insufficient scopes return SCOPE_INSUFFICIENT (403). Token provides current_scopes and required_scope in the error.",
        expected_sources=["authentication.md", "error-codes.md"],
        category="multi_chunk",
    ),
    # ── Ambiguous / vague ───────────────────────────────────────
    EvalCase(
        question="Tell me about security",
        expected_answer="Should cover API key best practices, OAuth, HMAC webhook verification, IP allowlisting",
        expected_sources=["authentication.md", "webhooks.md"],
        category="ambiguous",
    ),
    # ── No relevant docs ────────────────────────────────────────
    EvalCase(
        question="Does Nexus API support GraphQL subscriptions over WebSocket?",
        expected_answer="The documentation does not contain information about GraphQL subscriptions",
        expected_sources=[],
        category="no_answer",
    ),
    # ── Greeting ────────────────────────────────────────────────
    EvalCase(
        question="Hello!",
        expected_answer="Friendly greeting mentioning Nexus API documentation help",
        expected_sources=[],
        category="greeting",
    ),
    # ── Off-topic ───────────────────────────────────────────────
    EvalCase(
        question="What's the weather like in Tokyo today?",
        expected_answer="Polite redirect explaining it can only answer Nexus API questions",
        expected_sources=[],
        category="off_topic",
    ),
]
