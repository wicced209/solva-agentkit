# Copyright 2026 Jesse Armando Martinez Junior
# SPDX-License-Identifier: Apache-2.0
"""SOLVA action provider for Coinbase AgentKit (community contribution)."""

from .provider import (
    DEFAULT_BASE_URL,
    DiligenceSchema,
    SealSchema,
    SolvaActionProvider,
    VerifySchema,
    call_solva,
    solva_action_provider,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_BASE_URL",
    "DiligenceSchema",
    "SealSchema",
    "SolvaActionProvider",
    "VerifySchema",
    "__version__",
    "call_solva",
    "solva_action_provider",
]
