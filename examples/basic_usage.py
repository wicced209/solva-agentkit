# Copyright 2026 Jesse Armando Martinez Junior
# SPDX-License-Identifier: Apache-2.0
"""Add the SOLVA provider to an AgentKit instance.

This example makes no network call and spends nothing by itself. A paid
action first returns the HTTP 402 x402 challenge; paying it is a
separate, explicit step in the operator's own x402 client.
"""

from coinbase_agentkit import AgentKit, AgentKitConfig

from solva_agentkit import solva_action_provider


def main() -> None:
    AgentKit(AgentKitConfig(action_providers=[solva_action_provider()]))
    print("AgentKit ready with the SOLVA action provider.")


if __name__ == "__main__":
    main()
