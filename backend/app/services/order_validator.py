"""
Order Validation Engine.
Encapsulates domain validation rules cleanly for unit testing and reuse.
"""
from typing import List, Dict
from backend.app.models.order import Product, OrderStatus
from backend.app.schemas.order import OrderItemCreate
from backend.app.core.exceptions import (
    InsufficientStockError,
    ValidationRuleError,
    InvalidOrderStatusTransitionError
)

class OrderValidator:
    # Allowed status transitions
    ALLOWED_TRANSITIONS = {
        OrderStatus.PENDING: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
        OrderStatus.CONFIRMED: {OrderStatus.PROCESSING, OrderStatus.CANCELLED},
        OrderStatus.PROCESSING: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
        OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
        OrderStatus.DELIVERED: set(),
        OrderStatus.CANCELLED: set(),
    }

    @classmethod
    def validate_order_items(cls, items: List[OrderItemCreate]):
        if not items:
            raise ValidationRuleError("An order must contain at least one item.")
        
        seen_products = set()
        for item in items:
            if item.quantity <= 0:
                raise ValidationRuleError(f"Quantity for product ID {item.product_id} must be strictly positive.")
            if item.product_id in seen_products:
                raise ValidationRuleError(f"Duplicate product ID {item.product_id} detected in line items.")
            seen_products.add(item.product_id)

    @classmethod
    def validate_inventory(cls, items: List[OrderItemCreate], products_by_id: Dict[int, Product]):
        for item in items:
            product = products_by_id.get(item.product_id)
            if not product:
                raise ValidationRuleError(f"Product ID {item.product_id} was not found.")
            if not product.is_active:
                raise ValidationRuleError(f"Product '{product.name}' (SKU: {product.sku}) is currently discontinued/inactive.")
            if product.stock_quantity < item.quantity:
                raise InsufficientStockError(
                    f"Insufficient stock for product '{product.name}'. "
                    f"Requested: {item.quantity}, Available: {product.stock_quantity}."
                )

    @classmethod
    def validate_status_transition(cls, current_status: OrderStatus, new_status: OrderStatus):
        if current_status == new_status:
            return  # Idempotent
        
        valid_targets = cls.ALLOWED_TRANSITIONS.get(current_status, set())
        if new_status not in valid_targets:
            raise InvalidOrderStatusTransitionError(
                f"Illegal state transition from {current_status.value} to {new_status.value}."
            )
