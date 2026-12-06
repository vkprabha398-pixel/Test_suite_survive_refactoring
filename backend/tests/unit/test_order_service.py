"""
Unit Tests for OrderService.
Uses mock/stubbed repository to test high-level orchestration behavior independently of the DB.
"""
import pytest
from unittest.mock import MagicMock
from backend.app.services.order_service import OrderService
from backend.app.models.order import Customer, Product, Order, OrderStatus, CustomerTier
from backend.app.schemas.order import OrderCreate, OrderItemCreate
from backend.app.core.exceptions import ResourceNotFoundError, InsufficientStockError

class TestOrderServiceUnit:
    @pytest.fixture
    def mock_repo(self):
        return MagicMock()

    @pytest.fixture
    def order_service(self, mock_repo):
        return OrderService(repository=mock_repo)

    def test_get_customer_found(self, order_service, mock_repo):
        mock_customer = Customer(id=1, name="Alice", email="alice@test.com", tier=CustomerTier.STANDARD)
        mock_repo.get_customer.return_value = mock_customer

        customer = order_service.get_customer(1)
        assert customer.name == "Alice"
        mock_repo.get_customer.assert_called_once_with(1)

    def test_get_customer_not_found_raises(self, order_service, mock_repo):
        mock_repo.get_customer.return_value = None
        with pytest.raises(ResourceNotFoundError, match="Customer with ID 999 not found"):
            order_service.get_customer(999)

    def test_get_product_found(self, order_service, mock_repo):
        mock_product = Product(id=1, sku="SKU-1", name="Gadget", unit_price=25.0, stock_quantity=10, is_active=True)
        mock_repo.get_product.return_value = mock_product

        product = order_service.get_product(1)
        assert product.name == "Gadget"

    def test_get_product_not_found_raises(self, order_service, mock_repo):
        mock_repo.get_product.return_value = None
        with pytest.raises(ResourceNotFoundError, match="Product with ID 999 not found"):
            order_service.get_product(999)

    def test_preview_order_pricing_success(self, order_service, mock_repo):
        mock_customer = Customer(id=1, name="Bob", email="bob@test.com", tier=CustomerTier.SILVER)
        mock_repo.get_customer.return_value = mock_customer

        prod1 = Product(id=10, sku="SKU-10", name="Widget", unit_price=100.0, stock_quantity=5, is_active=True)
        mock_repo.get_products_by_ids.return_value = [prod1]

        breakdown = order_service.preview_order_pricing(
            customer_id=1,
            items=[{"product_id": 10, "quantity": 1}],
            promo_code="SAVE10"
        )
        # Subtotal: 100.0
        # Silver 5% off -> 5.0
        # Promo SAVE10 -> 10.0
        # Total discount: 15.0 -> Discounted: 85.0
        # Shipping (<100) -> 15.0
        # Tax (8% on 85) -> 6.80
        # Total: 85.0 + 15.0 + 6.80 = 106.80
        assert breakdown.subtotal == 100.0
        assert breakdown.tier_discount_amount == 5.0
        assert breakdown.promo_discount_amount == 10.0
        assert breakdown.final_total == 106.80

    def test_create_order_orchestration_success(self, order_service, mock_repo):
        mock_customer = Customer(id=1, name="Charlie", email="charlie@test.com", tier=CustomerTier.GOLD)
        mock_repo.get_customer.return_value = mock_customer

        prod1 = Product(id=10, sku="SKU-10", name="Item A", unit_price=50.0, stock_quantity=10, is_active=True)
        mock_repo.get_products_by_ids.return_value = [prod1]

        def fake_create_order(order):
            order.id = 101
            return order
        mock_repo.create_order.side_effect = fake_create_order

        payload = OrderCreate(
            customer_id=1,
            items=[OrderItemCreate(product_id=10, quantity=2)],
            promo_code="FREESHIP",
            notes="Please deliver before 5 PM"
        )

        order = order_service.create_order(payload)

        assert order.id == 101
        assert order.customer_id == 1
        assert order.subtotal == 100.0
        # Stock deducted:
        mock_repo.update_product_stock.assert_called_once_with(10, -2)
        mock_repo.create_order.assert_called_once()

    def test_update_order_status_to_cancelled_restores_inventory(self, order_service, mock_repo):
        order = Order(
            id=42,
            customer_id=1,
            status=OrderStatus.PENDING,
            subtotal=100.0,
            discount_amount=0.0,
            tax_amount=8.0,
            shipping_fee=15.0,
            total_amount=123.0
        )
        from backend.app.models.order import OrderItem
        order.items = [
            OrderItem(id=1, order_id=42, product_id=10, quantity=3, unit_price=20.0, total_price=60.0)
        ]
        mock_repo.get_order.return_value = order
        mock_repo.update_order_status.return_value = order

        updated = order_service.update_order_status(42, OrderStatus.CANCELLED)
        # Should restore 3 items to product 10
        mock_repo.update_product_stock.assert_called_once_with(10, 3)
        mock_repo.update_order_status.assert_called_once_with(42, OrderStatus.CANCELLED)

    def test_get_order_not_found_raises(self, order_service, mock_repo):
        mock_repo.get_order.return_value = None
        with pytest.raises(ResourceNotFoundError, match="Order with ID 999 not found"):
            order_service.get_order(999)

    def test_list_orders(self, order_service, mock_repo):
        mock_repo.list_orders.return_value = [Order(id=1), Order(id=2)]
        orders = order_service.list_orders(limit=10, skip=0)
        assert len(orders) == 2
        mock_repo.list_orders.assert_called_once_with(limit=10, skip=0)
