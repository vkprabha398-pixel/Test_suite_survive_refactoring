"""
Order Service Layer.
Coordinates repository queries, validation, pricing calculations, inventory deductions,
and order state management.
"""
from typing import List, Optional
from backend.app.repositories.order_repository import OrderRepository
from backend.app.models.order import Customer, Product, Order, OrderItem, OrderStatus, CustomerTier
from backend.app.schemas.order import OrderCreate, OrderPricingBreakdown
from backend.app.services.pricing_engine import PricingEngine
from backend.app.services.order_validator import OrderValidator
from backend.app.core.exceptions import ResourceNotFoundError

class OrderService:
    def __init__(self, repository: OrderRepository):
        self.repository = repository
        self.pricing_engine = PricingEngine()
        self.validator = OrderValidator()

    def get_customer(self, customer_id: int) -> Customer:
        customer = self.repository.get_customer(customer_id)
        if not customer:
            raise ResourceNotFoundError(f"Customer with ID {customer_id} not found.")
        return customer

    def get_product(self, product_id: int) -> Product:
        product = self.repository.get_product(product_id)
        if not product:
            raise ResourceNotFoundError(f"Product with ID {product_id} not found.")
        return product

    def preview_order_pricing(
        self,
        customer_id: int,
        items: List[dict],
        promo_code: Optional[str] = None
    ) -> OrderPricingBreakdown:
        customer = self.get_customer(customer_id)
        product_ids = [item["product_id"] for item in items]
        products = self.repository.get_products_by_ids(product_ids)
        product_map = {p.id: p for p in products}

        # Validate existence & price collection
        item_tuples = []
        for item in items:
            p_id = item["product_id"]
            qty = item["quantity"]
            if p_id not in product_map:
                raise ResourceNotFoundError(f"Product ID {p_id} not found.")
            item_tuples.append((product_map[p_id].unit_price, qty))

        breakdown = self.pricing_engine.compute_pricing_breakdown(
            items=item_tuples,
            tier=customer.tier,
            promo_code=promo_code
        )

        return OrderPricingBreakdown(
            subtotal=breakdown.subtotal,
            tier_discount_rate=breakdown.tier_discount_rate,
            tier_discount_amount=breakdown.tier_discount_amount,
            promo_discount_amount=breakdown.promo_discount_amount,
            total_discount=breakdown.total_discount,
            discounted_subtotal=breakdown.discounted_subtotal,
            tax_rate=breakdown.tax_rate,
            tax_amount=breakdown.tax_amount,
            shipping_fee=breakdown.shipping_fee,
            final_total=breakdown.final_total
        )

    def create_order(self, order_in: OrderCreate) -> Order:
        # 1. Structural item validation
        self.validator.validate_order_items(order_in.items)

        # 2. Customer validation
        customer = self.get_customer(order_in.customer_id)

        # 3. Product & inventory validation
        product_ids = [item.product_id for item in order_in.items]
        products = self.repository.get_products_by_ids(product_ids)
        product_map = {p.id: p for p in products}

        self.validator.validate_inventory(order_in.items, product_map)

        # 4. Pricing Calculation
        item_tuples = [(product_map[i.product_id].unit_price, i.quantity) for i in order_in.items]
        pricing = self.pricing_engine.compute_pricing_breakdown(
            items=item_tuples,
            tier=customer.tier,
            promo_code=order_in.promo_code
        )

        # 5. Inventory deduction
        for item in order_in.items:
            self.repository.update_product_stock(item.product_id, -item.quantity)

        # 6. Entity creation
        order = Order(
            customer_id=customer.id,
            status=OrderStatus.PENDING,
            subtotal=pricing.subtotal,
            discount_amount=pricing.total_discount,
            tax_amount=pricing.tax_amount,
            shipping_fee=pricing.shipping_fee,
            total_amount=pricing.final_total,
            promo_code=order_in.promo_code,
            notes=order_in.notes
        )

        for item in order_in.items:
            unit_price = product_map[item.product_id].unit_price
            order_item = OrderItem(
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=unit_price,
                total_price=round(unit_price * item.quantity, 2)
            )
            order.items.append(order_item)

        created_order = self.repository.create_order(order)
        return created_order

    def update_order_status(self, order_id: int, new_status: OrderStatus) -> Order:
        order = self.repository.get_order(order_id)
        if not order:
            raise ResourceNotFoundError(f"Order with ID {order_id} not found.")

        self.validator.validate_status_transition(order.status, new_status)

        # If transitioning to CANCELLED, restore inventory
        if new_status == OrderStatus.CANCELLED and order.status != OrderStatus.CANCELLED:
            for item in order.items:
                self.repository.update_product_stock(item.product_id, item.quantity)

        updated = self.repository.update_order_status(order_id, new_status)
        return updated

    def get_order(self, order_id: int) -> Order:
        order = self.repository.get_order(order_id)
        if not order:
            raise ResourceNotFoundError(f"Order with ID {order_id} not found.")
        return order

    def list_orders(self, limit: int = 50, skip: int = 0) -> List[Order]:
        return self.repository.list_orders(limit=limit, skip=skip)
