# Copyright 2026 Jesse Armando Martinez Junior
# SPDX-License-Identifier: Apache-2.0
"""SOLVA action provider for Coinbase AgentKit (community contribution).

This is a thin, open-source client. It contains no SOLVA / Jesse AI /
CRSMCPAI Alpha core code, ledger, keys, owner machinery, or corpus, and
it grants no access to any of them. It only sends three documented HTTP
requests to the public SOLVA Agent API.

Payment honesty: this provider holds no wallet, holds no private keys,
signs nothing, and spends nothing. The endpoints are paid x402 services
(USDC on Base). Without an operator-supplied x402 payment proof, a paid
endpoint answers HTTP 402 with its payment challenge; that challenge is
returned verbatim so the operator's own x402 client can decide whether
to pay and retry. Prices named in action descriptions are the prices at
the time of writing; the live 402 challenge is authoritative.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

try:  # Real dependencies, present in a normal AgentKit install.
    from pydantic import BaseModel, Field
except ImportError:  # Standalone fallback so the client logic is testable
    # with the standard library alone. AgentKit installs provide pydantic.

    class BaseModel:  # type: ignore[no-redef]
        """Minimal stand-in storing keyword arguments as attributes."""

        def __init__(self, **kwargs: Any) -> None:
            for key, value in kwargs.items():
                setattr(self, key, value)

    def Field(**_kwargs: Any) -> Any:  # type: ignore[no-redef]
        return None


try:
    from coinbase_agentkit import ActionProvider, WalletProvider, create_action
    from coinbase_agentkit.network import Network
except ImportError:  # Allows unit-testing the client without AgentKit.

    class ActionProvider:  # type: ignore[no-redef]
        def __init__(self, name: str = "", action_providers: Any = None) -> None:
            self.name = name
            self.action_providers = action_providers or []

        def __class_getitem__(cls, _item: Any) -> Any:
            return cls

    WalletProvider = object  # type: ignore[assignment,misc]
    Network = object  # type: ignore[assignment,misc]

    def create_action(**_kwargs: Any) -> Callable:  # type: ignore[no-redef]
        def decorator(fn: Callable) -> Callable:
            return fn

        return decorator


DEFAULT_BASE_URL = "https://jesse-ai.onrender.com"
PAYMENT_HEADER_ENV = "SOLVA_X402_PAYMENT_HEADER"
BASE_URL_ENV = "SOLVA_API_BASE_URL"
DEFAULT_TIMEOUT_SECONDS = 90

Opener = Callable[..., Any]


def _validate_base_url(base_url: str) -> str:
    """Require HTTPS (plain HTTP only for localhost development)."""
    parsed = urllib.parse.urlparse(base_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "https" and host:
        return base_url.rstrip("/")
    if parsed.scheme == "http" and host in {"localhost", "127.0.0.1", "::1"}:
        return base_url.rstrip("/")
    raise ValueError(
        "base_url must be an https URL (http is allowed only for localhost); "
        "refusing to send a payment proof to an unvalidated endpoint"
    )


def call_solva(
    path: str,
    payload: dict[str, Any],
    payment_header: str | None = None,
    *,
    base_url: str | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    opener: Opener = urllib.request.urlopen,
) -> str:
    """POST ``payload`` to a SOLVA Agent API endpoint and return text.

    On HTTP 402 the payment challenge is returned verbatim in a JSON
    envelope. Other HTTP errors and network failures are returned as a
    JSON envelope too, so an agent always receives a string. The payment
    proof, when supplied, is sent only as the ``X-PAYMENT`` header to the
    validated base URL and is never logged or echoed back.
    """
    if not path.startswith("/"):
        raise ValueError("path must start with '/'")
    resolved_base = _validate_base_url(
        base_url or os.environ.get(BASE_URL_ENV) or DEFAULT_BASE_URL
    )
    headers = {"Content-Type": "application/json"}
    proof = payment_header or os.environ.get(PAYMENT_HEADER_ENV)
    if proof:
        headers["X-PAYMENT"] = proof
    request = urllib.request.Request(
        resolved_base + path,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with opener(request, timeout=timeout) as response:
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        if exc.code == 402:
            return json.dumps(
                {
                    "status": 402,
                    "paid": False,
                    "challenge": body,
                    "note": (
                        "Payment required (x402, USDC on Base). Pay with "
                        "your own x402 client and retry with the proof. "
                        "This provider holds no wallet and spends nothing."
                    ),
                }
            )
        return json.dumps({"status": exc.code, "paid": False, "body": body})
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return json.dumps(
            {
                "status": None,
                "paid": False,
                "error": f"network error contacting SOLVA Agent API: {exc}",
            }
        )


class SealSchema(BaseModel):
    data: str = Field(description="Record to seal (JSON text or plain text)")


class VerifySchema(BaseModel):
    index: int = Field(description="Block index of the sealed record")


class DiligenceSchema(BaseModel):
    mint: str = Field(description="Solana token mint address")


def _require_non_empty(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value


def _require_index(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("index must be a non-negative integer")
    return value


class SolvaActionProvider(ActionProvider[WalletProvider]):  # type: ignore[valid-type,misc]
    """AgentKit action provider exposing three SOLVA Agent API actions.

    ``supports_network`` returns True for every network because these
    actions are offchain HTTPS calls; they do not read or write any
    chain through AgentKit. Payment, when the operator chooses to make
    it, settles separately in USDC on Base through the operator's own
    x402 client.
    """

    def __init__(
        self,
        base_url: str | None = None,
        payment_header: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        opener: Opener = urllib.request.urlopen,
    ) -> None:
        try:
            super().__init__("solva-action-provider", [])
        except Exception:  # Fallback base class shape differences.
            pass
        self._base_url = base_url
        self._payment_header = payment_header
        self._timeout = timeout
        self._opener = opener

    def _call(self, path: str, payload: dict[str, Any]) -> str:
        return call_solva(
            path,
            payload,
            payment_header=self._payment_header,
            base_url=self._base_url,
            timeout=self._timeout,
            opener=self._opener,
        )

    @create_action(
        name="solva-seal-record",
        description=(
            "Seal a record into an immutable append-only hash-chained "
            "ledger ($0.02 x402, USDC on Base, at time of writing; the "
            "live 402 challenge is authoritative)."
        ),
        schema=SealSchema,
    )
    def seal_record(self, args: dict[str, Any]) -> str:
        return self._call(
            "/agent/ledger/seal", {"data": _require_non_empty(args.get("data"), "data")}
        )

    @create_action(
        name="solva-verify-record",
        description=(
            "Re-verify a sealed record by block index ($0.005 x402, USDC "
            "on Base, at time of writing; the live 402 challenge is "
            "authoritative)."
        ),
        schema=VerifySchema,
    )
    def verify_record(self, args: dict[str, Any]) -> str:
        return self._call(
            "/agent/ledger/verify", {"index": _require_index(args.get("index"))}
        )

    @create_action(
        name="solva-token-diligence",
        description=(
            "Solana token diligence with a sourced PASS/CAUTION/AVOID "
            "verdict ($0.05 x402, USDC on Base, at time of writing; the "
            "live 402 challenge is authoritative). Not financial advice."
        ),
        schema=DiligenceSchema,
    )
    def token_diligence(self, args: dict[str, Any]) -> str:
        return self._call(
            "/agent/diligence", {"mint": _require_non_empty(args.get("mint"), "mint")}
        )

    def supports_network(self, network: Network) -> bool:  # type: ignore[valid-type]
        return True


def solva_action_provider(**kwargs: Any) -> SolvaActionProvider:
    """Factory matching the AgentKit action-provider convention."""
    return SolvaActionProvider(**kwargs)


__all__ = [
    "DEFAULT_BASE_URL",
    "DiligenceSchema",
    "SealSchema",
    "SolvaActionProvider",
    "VerifySchema",
    "call_solva",
    "solva_action_provider",
]
