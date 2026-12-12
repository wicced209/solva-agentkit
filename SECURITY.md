# Security policy

## What this package is

A thin, open-source client for three public SOLVA Agent API endpoints,
packaged as a Coinbase AgentKit action provider. It holds no wallet,
no private keys, and no credentials of its own; it signs nothing and
spends nothing. It contains no SOLVA, Jesse AI, or CRSMCPAI Alpha core
code, ledger, keys, owner machinery, or corpus.

## Handling payment proofs

- An x402 payment proof is supplied by the operator, per provider
  (`payment_header=...`) or via the `SOLVA_X402_PAYMENT_HEADER`
  environment variable. Treat it as a bearer credential: anyone holding
  it may be able to redeem it.
- The proof is sent only as the `X-PAYMENT` header to the configured
  base URL, which must be HTTPS (plain HTTP is accepted only for
  localhost development). It is never logged, echoed in results, or
  written to disk by this package.
- Do not commit a payment proof, wallet key, or API key to a
  repository, and do not paste one into an issue, log, or chat.

## Operator responsibilities

- Paying a 402 challenge happens in your own x402 client, under your
  own spending limits and approvals. Review the live challenge —
  amount, asset, network, and recipient — before paying; prices in the
  README are as of writing and the challenge is authoritative.
- Sealing a record proves it was sealed at a point in an append-only,
  hash-chained ledger; it does not prove the record's contents are
  true. Do not seal secrets: a sealed record is designed to be
  verifiable and hard to erase.
- Token diligence output is not financial advice. Verify independently
  before acting on it.

## Reporting a vulnerability

Please report suspected vulnerabilities privately to the maintainer
through GitHub (wicced209) rather than opening a public issue with
exploit details or any credential material. Include the affected file
or endpoint, what you observed, and the smallest reproduction that
does not involve real funds or someone else's data. There is no bug
bounty and no guaranteed response time; reports are read and acted on
in good faith.

## Supported versions

Only the latest release on the default branch is supported. This is a
newly listed community package with zero settled payments to date;
there is no SLA.
