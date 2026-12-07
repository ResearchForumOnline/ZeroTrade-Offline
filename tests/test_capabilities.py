import unittest
from zerotrade_common.contracts import TradingMode, mode_capabilities


class OfflineCapabilities(unittest.TestCase):
    def test_every_mode_denies_live_and_network_capabilities(self):
        for mode in TradingMode:
            with self.subTest(mode=mode):
                cap = mode_capabilities(mode)
                self.assertFalse(cap.live_orders_allowed)
                self.assertFalse(cap.market_data_live)
                self.assertFalse(cap.remote_uplink_allowed)
                self.assertFalse(cap.execution_simulated)


if __name__ == "__main__":
    unittest.main()
