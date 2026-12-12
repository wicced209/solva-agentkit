# Copyright 2026 Jesse Armando Martinez Junior
# SPDX-License-Identifier: Apache-2.0
"""Offline unit tests. No network, no wallet, no payment is ever made."""

import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "src")
)

from solva_agentkit import (  # noqa: E402
    SolvaActionProvider,
    call_solva,
    solva_action_provider,
)
from solva_agentkit.provider import _validate_base_url  # noqa: E402


class FakeResponse:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc: object) -> None:
        return None


def recording_opener(captured: dict, body: bytes = b'{"ok": true}'):
    def opener(request, timeout=None):
        captured["url"] = request.full_url
        captured["method"] = request.get_method()
        captured["headers"] = dict(request.header_items())
        captured["payload"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return FakeResponse(body)

    return opener


def http_error_opener(code: int, body: bytes):
    def opener(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, code, "error", hdrs=None, fp=io.BytesIO(body)
        )

    return opener


class CallSolvaTests(unittest.TestCase):
    def test_success_posts_json_to_default_base(self) -> None:
        captured: dict = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            result = call_solva(
                "/agent/ledger/seal", {"data": "hello"},
                opener=recording_opener(captured),
            )
        self.assertEqual(json.loads(result), {"ok": True})
        self.assertEqual(
            captured["url"], "https://jesse-ai.onrender.com/agent/ledger/seal"
        )
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["payload"], {"data": "hello"})
        self.assertNotIn("X-payment", captured["headers"])

    def test_payment_proof_sent_only_as_header(self) -> None:
        captured: dict = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            call_solva(
                "/agent/diligence", {"mint": "abc"},
                payment_header="proof-value",
                opener=recording_opener(captured),
            )
        self.assertEqual(captured["headers"].get("X-payment"), "proof-value")
        self.assertNotIn("proof-value", json.dumps(captured["payload"]))

    def test_payment_proof_from_environment(self) -> None:
        captured: dict = {}
        with mock.patch.dict(
            os.environ, {"SOLVA_X402_PAYMENT_HEADER": "env-proof"}, clear=True
        ):
            call_solva(
                "/agent/diligence", {"mint": "abc"},
                opener=recording_opener(captured),
            )
        self.assertEqual(captured["headers"].get("X-payment"), "env-proof")

    def test_402_challenge_returned_verbatim_and_unpaid(self) -> None:
        challenge = '{"x402Version": 1, "accepts": []}'
        with mock.patch.dict(os.environ, {}, clear=True):
            result = call_solva(
                "/agent/ledger/seal", {"data": "x"},
                opener=http_error_opener(402, challenge.encode()),
            )
        parsed = json.loads(result)
        self.assertEqual(parsed["status"], 402)
        self.assertFalse(parsed["paid"])
        self.assertEqual(parsed["challenge"], challenge)

    def test_other_http_error_returned_as_envelope(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            result = call_solva(
                "/agent/ledger/verify", {"index": 1},
                opener=http_error_opener(500, b"boom"),
            )
        parsed = json.loads(result)
        self.assertEqual(parsed["status"], 500)
        self.assertFalse(parsed["paid"])
        self.assertEqual(parsed["body"], "boom")

    def test_network_error_returned_as_envelope(self) -> None:
        def opener(request, timeout=None):
            raise urllib.error.URLError("unreachable")

        with mock.patch.dict(os.environ, {}, clear=True):
            result = call_solva(
                "/agent/ledger/verify", {"index": 1}, opener=opener
            )
        parsed = json.loads(result)
        self.assertIsNone(parsed["status"])
        self.assertFalse(parsed["paid"])
        self.assertIn("network error", parsed["error"])

    def test_base_url_validation(self) -> None:
        self.assertEqual(
            _validate_base_url("https://example.com/"), "https://example.com"
        )
        self.assertEqual(
            _validate_base_url("http://localhost:8000"),
            "http://localhost:8000",
        )
        for bad in ("http://example.com", "ftp://example.com", "example.com", ""):
            with self.assertRaises(ValueError):
                _validate_base_url(bad)

    def test_path_must_be_absolute(self) -> None:
        with self.assertRaises(ValueError):
            call_solva("agent/ledger/seal", {}, opener=recording_opener({}))


class ProviderActionTests(unittest.TestCase):
    def make_provider(self, captured: dict) -> SolvaActionProvider:
        return solva_action_provider(opener=recording_opener(captured))

    def test_factory_returns_provider(self) -> None:
        self.assertIsInstance(solva_action_provider(), SolvaActionProvider)

    def test_seal_action(self) -> None:
        captured: dict = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            self.make_provider(captured).seal_record({"data": "receipt"})
        self.assertTrue(captured["url"].endswith("/agent/ledger/seal"))
        self.assertEqual(captured["payload"], {"data": "receipt"})

    def test_verify_action(self) -> None:
        captured: dict = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            self.make_provider(captured).verify_record({"index": 7})
        self.assertTrue(captured["url"].endswith("/agent/ledger/verify"))
        self.assertEqual(captured["payload"], {"index": 7})

    def test_token_diligence_action(self) -> None:
        captured: dict = {}
        with mock.patch.dict(os.environ, {}, clear=True):
            self.make_provider(captured).token_diligence({"mint": "Mint111"})
        self.assertTrue(captured["url"].endswith("/agent/diligence"))
        self.assertEqual(captured["payload"], {"mint": "Mint111"})

    def test_input_validation(self) -> None:
        provider = solva_action_provider(opener=recording_opener({}))
        for call in (
            lambda: provider.seal_record({"data": "  "}),
            lambda: provider.seal_record({}),
            lambda: provider.verify_record({"index": -1}),
            lambda: provider.verify_record({"index": True}),
            lambda: provider.verify_record({"index": "3"}),
            lambda: provider.token_diligence({"mint": ""}),
        ):
            with self.assertRaises(ValueError):
                call()

    def test_supports_network_is_true(self) -> None:
        # Actions are offchain HTTPS calls; see provider docstring.
        self.assertTrue(solva_action_provider().supports_network(None))


if __name__ == "__main__":
    unittest.main()
