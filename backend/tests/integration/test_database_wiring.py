"""
Integration Tests for Database & Repository wiring.
Verifies real SQLite persistence, constraints, stock modifications, and cascading.
"""
from backend.app.models.order import Customer, Product, Order, OrderItem, OrderStatus, CustomerTier
from backend.app.repositories.order_repository import OrderRepository

class TestDatabaseRepositoryIntegration:
    def test_customer_creation_and_retrieval(self, db_session):
        repo = OrderRepository(db_session)
        customer = Customer(name="Diana Prince", email="diana@amazon.com", tier=CustomerTier.PLATINUM)
        saved = repo.create_customer(customer)

        assert saved.id is not None
        fetched = repo.get_customer(saved.id)
        assert fetched is not None
        assert fetched.name == "Diana Prince"
        assert fetched.tier == CustomerTier.PLATINUM

    def test_product_stock_update_atomic(self, db_session):
        repo = OrderRepository(db_session)
        product = Product(sku="ITEM-999", name="Headphones", unit_price=80.0, stock_quantity=10, is_active=True)
        saved = repo.create_product(product)

        # Deduct 3
        updated = repo.update_product_stock(saved.id, -3)
        assert updated.stock_quantity == 7

        # Restore 2
        restored = repo.update_product_stock(saved.id, 2)
        assert restored.stock_quantity == 9

    def test_order_cascade_persistence(self, db_session, seed_customer_and_product):
        repo = OrderRepository(db_session)
        cust = seed_customer_and_product["customer"]
        p1 = seed_customer_and_product["product1"]

        order = Order(
            customer_id=cust.id,
            status=OrderStatus.PENDING,
            subtotal=120.0,
            discount_amount=12.0,
            tax_amount=8.64,
            shipping_fee=0.0,
            total_amount=116.64,
            promo_code="WELCOME"
        )
        item = OrderItem(
            product_id=p1.id,
            quantity=1,
            unit_price=120.0,
            total_price=120.0
        )
        order.items.append(item)

        saved_order = repo.create_order(order)
        assert saved_order.id is not None
        assert len(saved_order.items) == 1

        # Query back in a clean query
        re_queried = repo.get_order(saved_order.id)
        assert re_queried is not None
        assert re_queried.customer.name == "John Doe"
        assert re_queried.items[0].product.name == "Mechanical Keyboard"
