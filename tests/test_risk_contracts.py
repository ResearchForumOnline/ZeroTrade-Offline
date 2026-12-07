from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMMON_PATH = ROOT / "libs" / "common" / "python"

if str(COMMON_PATH) not in sys.path:
    sys.path.insert(0, str(COMMON_PATH))

from zerotrade_common.contracts import (
    OrderDraft,
    OrderSide,
    RiskProfile,
    RiskContext,
    RiskPolicy,
    TradingMode,
)
from zerotrade_common.risk import evaluate_order


class RiskContractsTests(unittest.TestCase):
    def test_tiny_wallet_blocks_scale_in_and_weak_edge(self) -> None:
        draft = OrderDraft(
            node_id="node",
            mode=TradingMode.LIVE,
            strategy_id="tiny-wallet",
            symbol="SOL-USD",
            venue="paper-solana",
            side=OrderSide.BUY,
            quantity=1.0,
            notional_usd=15.0,
            expected_edge_bps=10.0,
            predicted_slippage_bps=8.0,
            predicted_spread_bps=10.0,
            liquidity_score=0.9,
            volatility_score=0.4,
            data_age_ms=1_000,
            is_scale_in=True,
        )
        policy = RiskPolicy(tiny_wallet_enabled=True)
        context = RiskContext(license_valid=True)
        result = evaluate_order(draft, policy, context)
        self.assertFalse(result.approved)
        codes = {reason.code for reason in result.reasons}
        self.assertIn("tiny_wallet_edge", codes)
        self.assertIn("tiny_wallet_scale_in", codes)

    def test_regular_policy_approves_healthy_order(self) -> None:
        draft = OrderDraft(
            node_id="node",
            mode=TradingMode.PAPER,
            strategy_id="swing",
            symbol="SOL-USD",
            venue="paper-solana",
            side=OrderSide.BUY,
            quantity=1.0,
            notional_usd=10.0,
            expected_edge_bps=55.0,
            predicted_slippage_bps=4.0,
            predicted_spread_bps=6.0,
            liquidity_score=0.8,
            volatility_score=0.4,
            data_age_ms=1_000,
        )
        result = evaluate_order(draft, RiskPolicy(), RiskContext())
        self.assertTrue(result.approved)

    def test_mode_mismatch_is_blocked(self) -> None:
        draft = OrderDraft(
            node_id="node",
            mode=TradingMode.LIVE,
            strategy_id="swing",
            symbol="SOL-USD",
            venue="paper-solana",
            side=OrderSide.BUY,
            quantity=1.0,
            notional_usd=10.0,
            expected_edge_bps=55.0,
        )
        context = RiskContext(
            runtime_mode=TradingMode.PAPER,
            live_mode_enabled=False,
            risk_profile=RiskProfile.STANDARD,
        )
        result = evaluate_order(draft, RiskPolicy(), context)
        self.assertFalse(result.approved)
        self.assertIn("mode_mismatch", {reason.code for reason in result.reasons})


if __name__ == "__main__":
    unittest.main()
