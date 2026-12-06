"""
Unit Tests for PricingEngine.
Tests observable calculation behaviors independently of database persistence.
"""
import pytest
from backend.app.models.order import CustomerTier
from backend.app.services.pricing_engine import PricingEngine
from backend.app.core.exceptions import InvalidPromoCodeError

class TestPricingEngine:
    def test_calculate_subtotal_normal(self):
        items = [(10.0, 2), (25.5, 3), (100.0, 1)]
        # 20.0 + 76.5 + 100.0 = 196.50
        assert PricingEngine.calculate_subtotal(items) == 196.50

    def test_calculate_subtotal_empty(self):
        assert PricingEngine.calculate_subtotal([]) == 0.0

    def test_calculate_subtotal_rounding(self):
        items = [(10.333, 3)]
        assert PricingEngine.calculate_subtotal(items) == 31.0

    @pytest.mark.parametrize("tier,expected_rate", [
        (CustomerTier.STANDARD, 0.0),
        (CustomerTier.SILVER, 0.05),
        (CustomerTier.GOLD, 0.10),
        (CustomerTier.PLATINUM, 0.15),
    ])
    def test_tier_discount_rates(self, tier, expected_rate):
        subtotal = 200.0
        rate, discount = PricingEngine.calculate_tier_discount(subtotal, tier)
        assert rate == expected_rate
        assert discount == round(subtotal * expected_rate, 2)

    def test_calculate_promo_discount_valid(self):
        discount = PricingEngine.calculate_promo_discount("SAVE10", 100.0)
        assert discount == 10.0

        discount20 = PricingEngine.calculate_promo_discount("SAVE20", 50.0)
        assert discount20 == 20.0

    def test_calculate_promo_discount_capped_at_subtotal(self):
        # A $50 discount on a $15 item should cap discount at $15
        discount = PricingEngine.calculate_promo_discount("CYBER50", 15.0)
        assert discount == 15.0

    def test_calculate_promo_discount_invalid(self):
        with pytest.raises(InvalidPromoCodeError):
            PricingEngine.calculate_promo_discount("FAKE_CODE", 100.0)

    def test_shipping_fee_standard(self):
        # Under 100.0 without freeship promo incurs $15 shipping fee
        assert PricingEngine.calculate_shipping(99.99) == 15.0

    def test_shipping_fee_free_threshold(self):
        assert PricingEngine.calculate_shipping(100.0) == 0.0
        assert PricingEngine.calculate_shipping(250.0) == 0.0

    def test_shipping_fee_freeship_promo(self):
        assert PricingEngine.calculate_shipping(25.0, promo_code="FREESHIP") == 0.0

    def test_tax_calculation_default(self):
        # 8% of 100 is 8.0
        assert PricingEngine.calculate_tax(100.0) == 8.0
        assert PricingEngine.calculate_tax(12.50, tax_rate=0.10) == 1.25

    def test_full_pricing_breakdown_pipeline(self):
        # Subtotal: (50.0 * 2) = 100.0
        # Gold Tier: 10% off -> tier_discount = 10.0
        # Promo SAVE10: 10.0 flat off remaining 90.0 -> total discount = 20.0
        # Discounted Subtotal: 80.0
        # Tax: 8% on 80.0 = 6.40
        # Shipping: Discounted subtotal (80.0) < 100.0 -> 15.00
        # Final Total: 80.0 + 6.40 + 15.0 = 101.40
        items = [(50.0, 2)]
        breakdown = PricingEngine.compute_pricing_breakdown(
            items=items,
            tier=CustomerTier.GOLD,
            promo_code="SAVE10"
        )
        assert breakdown.subtotal == 100.0
        assert breakdown.tier_discount_rate == 0.10
        assert breakdown.tier_discount_amount == 10.0
        assert breakdown.promo_discount_amount == 10.0
        assert breakdown.total_discount == 20.0
        assert breakdown.discounted_subtotal == 80.0
        assert breakdown.tax_amount == 6.40
        assert breakdown.shipping_fee == 15.0
        assert breakdown.final_total == 101.40
