import math
import unittest
from zerotrade_common.contracts import OrderDraft, OrderSide, RiskContext, RiskPolicy, TradingMode
from zerotrade_common.risk import evaluate_order


def draft(**changes):
    fields = dict(node_id='test-node', mode=TradingMode.PAPER, strategy_id='test',
                  symbol='EXAMPLE', venue='simulated', side=OrderSide.BUY,
                  quantity=1.0, notional_usd=10.0, expected_edge_bps=60.0)
    fields.update(changes)
    return OrderDraft(**fields)


def codes(result):
    return {item.code for item in result.reasons}


class OfflineSafetyTests(unittest.TestCase):
    def test_live_is_rejected_even_if_context_claims_it_is_armed(self):
        result = evaluate_order(draft(mode=TradingMode.LIVE), RiskPolicy(),
                                RiskContext(runtime_mode=TradingMode.LIVE, live_mode_enabled=True, license_valid=True))
        self.assertFalse(result.approved)
        self.assertIn('live_unavailable', codes(result))

    def test_nonfinite_or_negative_order_values_are_rejected(self):
        for changes in ({'notional_usd': math.nan}, {'quantity': math.inf},
                        {'notional_usd': -1}, {'quantity': 0}, {'data_age_ms': -1}, {'quantity': 10**1000},
                        {'liquidity_score': 1.1}):
            with self.subTest(changes=changes):
                result = evaluate_order(draft(**changes), RiskPolicy(), RiskContext())
                self.assertFalse(result.approved)
                self.assertIn('invalid_numeric_input', codes(result))

    def test_nonfinite_policy_and_context_are_rejected(self):
        for policy, ctx in ((RiskPolicy(max_position_notional_usd=math.nan), RiskContext()),
                            (RiskPolicy(), RiskContext(current_daily_loss_usd=math.inf))):
            result = evaluate_order(draft(), policy, ctx)
            self.assertFalse(result.approved)
            self.assertIn('invalid_numeric_input', codes(result))

    def test_kill_switch_and_stale_data_block(self):
        result = evaluate_order(draft(data_age_ms=10000), RiskPolicy(), RiskContext(kill_switch_engaged=True))
        self.assertFalse(result.approved)
        self.assertTrue({'kill_switch', 'stale_data'} <= codes(result))

    def test_healthy_paper_case_is_an_illustrative_approval(self):
        result = evaluate_order(draft(), RiskPolicy(), RiskContext())
        self.assertTrue(result.approved)


if __name__ == '__main__':
    unittest.main()
