"""
Regression Test Suite.
Demonstrates a genuine business logic regression catching a compounding order discount bug.
"""
import pytest
from backend.app.models.order import CustomerTier
from backend.app.services.pricing_engine import PricingEngine

class TestPricingRegression:
    """
    REGRESSION DEMONSTRATION:
    Scenario: A Gold Customer (10% Tier Discount) applies a promo code (SAVE20 = $20 flat off)
    on a $100.00 subtotal order.

    Correct Business Rule:
    1. Tier discount is calculated on the gross subtotal: 10% of $100 = $10.00.
    2. Promo code discount is then applied: $20.00.
    3. Total discount = $10.00 + $20.00 = $30.00.
    4. Net subtotal before tax and shipping = $70.00.

    The Bug Introduced During Early Development:
    The developer accidentally applied promo discount to the subtotal *before* computing
    the percentage-based tier discount:
    subtotal_after_promo = $100 - $20 = $80.
    tier_discount = 10% of $80 = $8.00.
    total_discount = $20 + $8 = $28.00 (Customer was shortchanged by $2.00!).

    This test asserts the verified, fixed business logic behavior.
    """

    def test_promo_and_tier_compounding_order(self):
        items = [(100.0, 1)]  # Subtotal $100.00
        tier = CustomerTier.GOLD  # 10% off
        promo = "SAVE20"          # $20.00 flat off

        breakdown = PricingEngine.compute_pricing_breakdown(
            items=items,
            tier=tier,
            promo_code=promo
        )

        # Gross Subtotal
        assert breakdown.subtotal == 100.0

        # Tier discount must be exactly 10% of $100.00 = $10.00
        assert breakdown.tier_discount_amount == 10.0

        # Promo discount must be $20.00
        assert breakdown.promo_discount_amount == 20.0

        # Total discount must be $30.00 (Not the buggy $28.00)
        assert breakdown.total_discount == 30.0

        # Net discounted subtotal must be $70.00
        assert breakdown.discounted_subtotal == 70.0

    def test_promo_exceeding_subtotal_after_tier_discount(self):
        """
        Boundary condition: Promo code value exceeds the balance after tier discount.
        E.g., $50 subtotal with Platinum (15% off = $7.50, balance $42.50) using CYBER50 ($50 off).
        Discounted subtotal must not become negative.
        """
        items = [(50.0, 1)]
        tier = CustomerTier.PLATINUM
        promo = "CYBER50"

        breakdown = PricingEngine.compute_pricing_breakdown(
            items=items,
            tier=tier,
            promo_code=promo
        )

        assert breakdown.subtotal == 50.0
        assert breakdown.tier_discount_amount == 7.50
        # Promo discount must be capped at $42.50
        assert breakdown.promo_discount_amount == 42.50
        assert breakdown.discounted_subtotal == 0.0
        assert breakdown.total_discount == 50.0

    def test_freeship_preserves_discounted_subtotal_calculations(self):
        """
        Regression check: FREESHIP promo code ($0 discount) should not alter tier discounts
        and should zero out shipping.
        """
        items = [(50.0, 1)]
        breakdown = PricingEngine.compute_pricing_breakdown(
            items=items,
            tier=CustomerTier.SILVER,
            promo_code="FREESHIP"
        )

        assert breakdown.subtotal == 50.0
        assert breakdown.tier_discount_amount == 2.50
        assert breakdown.shipping_fee == 0.0
        assert breakdown.final_total == round(47.50 + (47.50 * 0.08), 2)
