## Endpoint pointers (updated 2026-12-12)

- **Primary (AWS):** https://18-225-79-249.sslip.io
- Health: https://18-225-79-249.sslip.io/health
- MCP bridge: https://18-225-79-249.sslip.io/mcp
- **Backup (Render):** https://jesse-ai.onrender.com

Use the AWS primary endpoint first; fall back to the Render backup only if AWS is unreachable. Machine-readable pointers are in `endpoints.json`.

# SOLVA action provider for Coinbase AgentKit

A community action provider that lets a [Coinbase AgentKit](https://github.com/coinbase/agentkit)
agent seal a receipt of what it did, verify a sealed receipt before
trusting one, and run Solana token diligence before a swap. Proposed to
the AgentKit maintainers in
[coinbase/agentkit#1719](https://github.com/coinbase/agentkit/issues/1719);
this repository is the standalone, publish-ready package. It is not an
official Coinbase or AgentKit project.

Author: Jesse Armando Martinez Junior (GitHub
[wicced209](https://github.com/wicced209)). Jesse is legally blind and
builds by voice. Not a Silicon Valley figurehead or a VC — just Jesse
trying to build something that helps people.

## Actions

| Action | Endpoint | Price at time of writing |
| --- | --- | --- |
| `solva-seal-record` | `POST /agent/ledger/seal` | $0.02 |
| `solva-verify-record` | `POST /agent/ledger/verify` | $0.005 |
| `solva-token-diligence` | `POST /agent/diligence` | $0.05 |

The endpoints are paid [x402](https://www.x402.org/) services on the
SOLVA Agent API, settled in USDC on Base. Endpoint documentation:
<https://wicced209.github.io/jesse-ai-website/agent-api.html>

## Honest limits — read this first

- **This provider holds no wallet, no private keys, signs nothing, and
  spends nothing.** Without an operator-supplied x402 payment proof, a
  paid call returns the HTTP 402 payment challenge verbatim. Paying that
  challenge is a separate, explicit step in your own x402 client, under
  your own spending controls. Nothing here can move funds.
- **Newly listed; zero settled payments; no customers claimed.** The
  SOLVA Agent API is live, but as of this writing no payment has ever
  settled through these lanes and there are no customers to point to.
  Judge the demo and the sealed record, not a track record that does
  not exist yet.
- **Prices can change.** The prices above are the prices at the time of
  writing. The live HTTP 402 challenge returned by the endpoint is
  authoritative; check it before paying.
- **Token diligence is not financial advice.** It returns a sourced
  PASS / CAUTION / AVOID verdict. Sources can be incomplete or wrong;
  verify independently before acting, and never treat a verdict as a
  recommendation to buy or sell.
- **Sealing proves a record was sealed, not that it is true.** A sealed
  record is append-only and hash-chained, so later alteration is
  detectable and corrections supersede rather than erase. It cannot
  make a false statement true, and "immutable" here means append-only
  with detectable tampering — not that a host can never be lost.
- **Availability is best-effort.** The API runs on hosted
  infrastructure; there is no uptime guarantee, SLA, or support
  commitment. Network and HTTP failures are returned to the agent as a
  JSON envelope instead of raising.
- **Only three actions are exposed.** Other SOLVA Agent API services
  exist but are deliberately not wrapped here yet.
- **`supports_network` returns true for every network** because these
  actions are offchain HTTPS calls. They do not read or write any chain
  through AgentKit; payment settles separately in USDC on Base through
  your own x402 client.
- **Scope of the open-source grant.** This repository is a thin client.
  It contains no SOLVA, Jesse AI, or CRSMCPAI Alpha core code, ledger,
  keys, owner machinery, or corpus, and using it grants no access to
  any of them. See `NOTICE`.

## Install

Requires Python 3.10+, `coinbase-agentkit`, and `pydantic` (declared in
`pyproject.toml`).

```bash
pip install .
```

## Usage

```python
from coinbase_agentkit import AgentKit, AgentKitConfig
from solva_agentkit import solva_action_provider

agent_kit = AgentKit(
    AgentKitConfig(action_providers=[solva_action_provider()])
)
```

Calling an action without a payment proof returns the 402 challenge:

```python
provider = solva_action_provider()
print(provider.seal_record({"data": "agent swapped 10 USDC, tx 0x..."}))
# {"status": 402, "paid": false, "challenge": "...", "note": "..."}
```

After paying the challenge with your own x402 client, retry with the
proof, either per provider or via the environment:

```python
provider = solva_action_provider(payment_header="<x402 payment proof>")
```

```bash
export SOLVA_X402_PAYMENT_HEADER="<x402 payment proof>"
```

The proof is sent only as the `X-PAYMENT` header to the configured base
URL and is never logged or echoed. The base URL defaults to
`https://jesse-ai.onrender.com` and can be overridden with the
`base_url` argument or `SOLVA_API_BASE_URL`; it must be HTTPS (plain
HTTP is accepted only for localhost development).

## Tests

Offline unit tests — no network, no wallet, no payment:

```bash
python3 -m unittest discover -s tests -v
```

The client logic also runs without AgentKit or pydantic installed (the
tests exercise that fallback), but real use needs both.

## Custom work

Demo first, pre-payment, then work. Jesse does not finance client jobs
out of his own pocket. Trying the public endpoints costs cents per
call.

## License

Apache-2.0. See `LICENSE` and `NOTICE`. SOLVA, Jesse AI, and CRSMCPAI
Alpha names and marks are not licensed by this repository.
