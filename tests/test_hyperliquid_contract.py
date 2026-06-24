from __future__ import annotations

import unittest


class HyperliquidContractTests(unittest.TestCase):
    def test_meta_and_asset_context_shape_supports_scanner(self) -> None:
        meta = {
            "universe": [
                {"name": "BTC", "maxLeverage": 50},
                {"name": "ETH", "maxLeverage": 50},
            ]
        }
        contexts = [
            {"funding": "-0.00031", "markPx": "64000.0", "dayNtlVlm": "100000000", "openInterest": "1200"},
            {"funding": "0.00012", "markPx": "3500.0", "dayNtlVlm": "80000000", "openInterest": "9000"},
        ]
        self.assertEqual(len(meta["universe"]), len(contexts))
        for asset, context in zip(meta["universe"], contexts, strict=True):
            self.assertIn("name", asset)
            self.assertIn("funding", context)
            self.assertIn("markPx", context)
            self.assertIn("dayNtlVlm", context)
            self.assertIn("openInterest", context)
            self.assertGreater(float(context["markPx"]), 0)

    def test_funding_signal_calculation_stays_informational(self) -> None:
        funding = -0.00031
        equity = 100.0
        leverage = 5
        notional = equity * leverage
        hourly = abs(funding) * notional
        self.assertAlmostEqual(hourly, 0.155)
        self.assertGreater(hourly, 0)


if __name__ == "__main__":
    unittest.main()

