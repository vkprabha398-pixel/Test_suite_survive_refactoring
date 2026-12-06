"""
Domain Calculation Engines.
Cleanly decoupled, deterministic, highly testable business logic components.
"""
from typing import Dict, List, Tuple
from dataclasses import dataclass
from backend.app.models.order import CustomerTier
from backend.app.core.exceptions import InvalidPromoCodeError

@dataclass
class CalculationResult:
    subtotal: float
    tier_discount_rate: float
    tier_discount_amount: float
    promo_discount_amount: float
    total_discount: float
    discounted_subtotal: float
    tax_rate: float
    tax_amount: float
    shipping_fee: float
    final_total: float

class PricingEngine:
    TIER_RATES: Dict[CustomerTier, float] = {
        CustomerTier.STANDARD: 0.0,
        CustomerTier.SILVER: 0.05,
        CustomerTier.GOLD: 0.10,
        CustomerTier.PLATINUM: 0.15,
    }

    VALID_PROMOS: Dict[str, float] = {
        "SAVE10": 10.0,
        "SAVE20": 20.0,
        "CYBER50": 50.0,
        "FREESHIP": 0.0,
    }

    DEFAULT_TAX_RATE: float = 0.08
    FREE_SHIPPING_THRESHOLD: float = 100.0
    STANDARD_SHIPPING_FEE: float = 15.0

    @classmethod
    def calculate_subtotal(cls, items: List[Tuple[float, int]]) -> float:
        """
        Calculates line items sum: sum(unit_price * quantity).
        Rounds to 2 decimal places.
        """
        raw = sum(price * qty for price, qty in items)
        return round(raw, 2)

    @classmethod
    def calculate_tier_discount(cls, subtotal: float, tier: CustomerTier) -> Tuple[float, float]:
        """
        Returns (rate, discount_amount).
        """
        rate = cls.TIER_RATES.get(tier, 0.0)
        discount_amount = round(subtotal * rate, 2)
        return rate, discount_amount

    @classmethod
    def calculate_promo_discount(cls, promo_code: str, subtotal: float) -> float:
        """
        Calculates flat promo deduction.
        Cannot exceed subtotal.
        Raises InvalidPromoCodeError if unknown.
        """
        code = promo_code.strip().upper()
        if code not in cls.VALID_PROMOS:
            raise InvalidPromoCodeError(f"Promo code '{promo_code}' is invalid or expired.")
        
        flat_off = cls.VALID_PROMOS[code]
        # Ensure promo cannot exceed remaining subtotal
        return min(flat_off, subtotal)

    @classmethod
    def calculate_shipping(cls, discounted_subtotal: float, promo_code: str = None) -> float:
        """
        Free shipping if discounted subtotal >= $100 or FREESHIP promo code used.
        Otherwise $15.00.
        """
        if promo_code and promo_code.strip().upper() == "FREESHIP":
            return 0.0
        if discounted_subtotal >= cls.FREE_SHIPPING_THRESHOLD:
            return 0.0
        return cls.STANDARD_SHIPPING_FEE

    @classmethod
    def calculate_tax(cls, taxable_amount: float, tax_rate: float = None) -> float:
        """
        Calculates tax on taxable amount.
        """
        rate = tax_rate if tax_rate is not None else cls.DEFAULT_TAX_RATE
        return round(taxable_amount * rate, 2)

    @classmethod
    def compute_pricing_breakdown(
        cls,
        items: List[Tuple[float, int]],
        tier: CustomerTier = CustomerTier.STANDARD,
        promo_code: str = None,
        tax_rate: float = None
    ) -> CalculationResult:
        """
        Full deterministic pricing pipeline.
        Calculates:
        1. Subtotal
        2. Tier Discount
        3. Promo Discount
        4. Discounted Subtotal
        5. Tax (on Discounted Subtotal)
        6. Shipping Fee (evaluated on Discounted Subtotal)
        7. Final Total = Discounted Subtotal + Tax + Shipping
        """
        subtotal = cls.calculate_subtotal(items)
        rate, tier_discount = cls.calculate_tier_discount(subtotal, tier)

        promo_discount = 0.0
        if promo_code:
            remaining_after_tier = max(0.0, subtotal - tier_discount)
            promo_discount = cls.calculate_promo_discount(promo_code, remaining_after_tier)

        total_discount = round(tier_discount + promo_discount, 2)
        discounted_subtotal = round(max(0.0, subtotal - total_discount), 2)

        rate_tax = tax_rate if tax_rate is not None else cls.DEFAULT_TAX_RATE
        tax_amount = cls.calculate_tax(discounted_subtotal, rate_tax)

        shipping_fee = cls.calculate_shipping(discounted_subtotal, promo_code)

        final_total = round(discounted_subtotal + tax_amount + shipping_fee, 2)

        return CalculationResult(
            subtotal=subtotal,
            tier_discount_rate=rate,
            tier_discount_amount=tier_discount,
            promo_discount_amount=promo_discount,
            total_discount=total_discount,
            discounted_subtotal=discounted_subtotal,
            tax_rate=rate_tax,
            tax_amount=tax_amount,
            shipping_fee=shipping_fee,
            final_total=final_total
        )
