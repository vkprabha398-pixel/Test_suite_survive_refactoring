"""
Unit Tests for OrderValidator.
Tests domain validation rules, inventory constraints, and state machine transitions.
"""
import pytest
from backend.app.models.order import Product, OrderStatus
from backend.app.schemas.order import OrderItemCreate
from backend.app.services.order_validator import OrderValidator
from backend.app.core.exceptions import (
    InsufficientStockError,
    ValidationRuleError,
    InvalidOrderStatusTransitionError
)

class TestOrderValidator:
    def test_validate_order_items_empty(self):
        with pytest.raises(ValidationRuleError, match="must contain at least one item"):
            OrderValidator.validate_order_items([])

    def test_validate_order_items_negative_qty(self):
        # We test that OrderValidator catches zero or negative quantity if constructed or passed
        item = OrderItemCreate.model_construct(product_id=1, quantity=-2)
        with pytest.raises(ValidationRuleError, match="strictly positive"):
            OrderValidator.validate_order_items([item])

    def test_validate_order_items_duplicate_product(self):
        items = [
            OrderItemCreate(product_id=1, quantity=2),
            OrderItemCreate(product_id=1, quantity=3)
        ]
        with pytest.raises(ValidationRuleError, match="Duplicate product ID"):
            OrderValidator.validate_order_items(items)

    def test_validate_inventory_success(self):
        items = [OrderItemCreate(product_id=1, quantity=5)]
        products = {
            1: Product(id=1, sku="SKU-1", name="Widget", unit_price=10.0, stock_quantity=10, is_active=True)
        }
        # Should not raise
        OrderValidator.validate_inventory(items, products)

    def test_validate_inventory_missing_product(self):
        items = [OrderItemCreate(product_id=999, quantity=1)]
        products = {}
        with pytest.raises(ValidationRuleError, match="was not found"):
            OrderValidator.validate_inventory(items, products)

    def test_validate_inventory_inactive_product(self):
        items = [OrderItemCreate(product_id=1, quantity=1)]
        products = {
            1: Product(id=1, sku="SKU-1", name="Old Widget", unit_price=10.0, stock_quantity=10, is_active=False)
        }
        with pytest.raises(ValidationRuleError, match="inactive"):
            OrderValidator.validate_inventory(items, products)

    def test_validate_inventory_insufficient_stock(self):
        items = [OrderItemCreate(product_id=1, quantity=20)]
        products = {
            1: Product(id=1, sku="SKU-1", name="Widget", unit_price=10.0, stock_quantity=5, is_active=True)
        }
        with pytest.raises(InsufficientStockError, match="Insufficient stock"):
            OrderValidator.validate_inventory(items, products)

    def test_validate_status_transition_valid(self):
        # Valid lifecycle progression
        OrderValidator.validate_status_transition(OrderStatus.PENDING, OrderStatus.CONFIRMED)
        OrderValidator.validate_status_transition(OrderStatus.CONFIRMED, OrderStatus.PROCESSING)
        OrderValidator.validate_status_transition(OrderStatus.PROCESSING, OrderStatus.SHIPPED)
        OrderValidator.validate_status_transition(OrderStatus.SHIPPED, OrderStatus.DELIVERED)
        OrderValidator.validate_status_transition(OrderStatus.PENDING, OrderStatus.CANCELLED)

    def test_validate_status_transition_idempotent(self):
        # Same status should pass as no-op
        OrderValidator.validate_status_transition(OrderStatus.PENDING, OrderStatus.PENDING)

    def test_validate_status_transition_illegal(self):
        with pytest.raises(InvalidOrderStatusTransitionError, match="Illegal state transition"):
            # Cannot jump directly from PENDING to DELIVERED
            OrderValidator.validate_status_transition(OrderStatus.PENDING, OrderStatus.DELIVERED)

        with pytest.raises(InvalidOrderStatusTransitionError, match="Illegal state transition"):
            # Cannot transition out of DELIVERED
            OrderValidator.validate_status_transition(OrderStatus.DELIVERED, OrderStatus.PROCESSING)
