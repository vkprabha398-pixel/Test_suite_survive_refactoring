"""
Full API-to-Database Integration Tests.
Executes complete HTTP calls through FastAPI using TestClient against the in-memory SQLite DB.
Verifies status codes, response contracts, business constraints, and real persistence side-effects.
"""
from fastapi.testclient import TestClient
from backend.app.models.order import CustomerTier, OrderStatus

class TestApiToDatabaseIntegration:
    def test_health_check_endpoint(self, client: TestClient):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "Test Suite That Survives Refactoring" in data["service"]

    def test_customer_creation_api(self, client: TestClient):
        payload = {
            "name": "Sarah Connor",
            "email": "sarah@resistance.org",
            "tier": "PLATINUM"
        }
        res = client.post("/api/customers", json=payload)
        assert res.status_code == 201
        data = res.json()
        assert data["id"] > 0
        assert data["name"] == "Sarah Connor"
        assert data["tier"] == "PLATINUM"

    def test_product_creation_and_get_api(self, client: TestClient):
        payload = {
            "sku": "MONITOR-4K",
            "name": "UltraHD 32-inch Monitor",
            "unit_price": 450.0,
            "stock_quantity": 8
        }
        res = client.post("/api/products", json=payload)
        assert res.status_code == 201
        prod_id = res.json()["id"]

        get_res = client.get(f"/api/products/{prod_id}")
        assert get_res.status_code == 200
        assert get_res.json()["sku"] == "MONITOR-4K"

    def test_order_creation_flow_with_inventory_deduction(self, client: TestClient, seed_customer_and_product):
        cust_id = seed_customer_and_product["customer"].id
        p1_id = seed_customer_and_product["product1"].id
        initial_stock = seed_customer_and_product["product1"].stock_quantity  # 15

        order_payload = {
            "customer_id": cust_id,
            "items": [{"product_id": p1_id, "quantity": 2}],
            "promo_code": "SAVE10",
            "notes": "Fast express shipping requested"
        }

        # 1. Place order
        res = client.post("/api/orders", json=order_payload)
        assert res.status_code == 201
        order_data = res.json()

        assert order_data["id"] > 0
        assert order_data["customer_id"] == cust_id
        assert order_data["status"] == "PENDING"
        # Subtotal: 2 * 120 = 240
        # Tier Gold (10% of 240) = 24.0
        # Promo SAVE10 = 10.0
        # Total discount: 34.0
        # Discounted subtotal: 206.0
        # Shipping: >= 100 -> Free (0.0)
        # Tax: 8% of 206.0 = 16.48
        # Final Total: 206.0 + 16.48 = 222.48
        assert order_data["subtotal"] == 240.0
        assert order_data["discount_amount"] == 34.0
        assert order_data["shipping_fee"] == 0.0
        assert order_data["tax_amount"] == 16.48
        assert order_data["total_amount"] == 222.48

        # 2. Verify stock deducted in DB
        prod_res = client.get(f"/api/products/{p1_id}")
        assert prod_res.json()["stock_quantity"] == initial_stock - 2

    def test_order_creation_insufficient_stock_fails(self, client: TestClient, seed_customer_and_product):
        cust_id = seed_customer_and_product["customer"].id
        p2_id = seed_customer_and_product["product2"].id  # stock is 20

        order_payload = {
            "customer_id": cust_id,
            "items": [{"product_id": p2_id, "quantity": 999}]
        }
        res = client.post("/api/orders", json=order_payload)
        assert res.status_code == 400
        assert "Insufficient stock" in res.json()["detail"]

    def test_order_status_progression_and_cancellation_restock(self, client: TestClient, seed_customer_and_product):
        cust_id = seed_customer_and_product["customer"].id
        p1_id = seed_customer_and_product["product1"].id
        initial_stock = seed_customer_and_product["product1"].stock_quantity

        # Create order
        res = client.post("/api/orders", json={
            "customer_id": cust_id,
            "items": [{"product_id": p1_id, "quantity": 5}]
        })
        order_id = res.json()["id"]

        # Stock is now initial - 5
        assert client.get(f"/api/products/{p1_id}").json()["stock_quantity"] == initial_stock - 5

        # Progress to CONFIRMED
        patch_res = client.patch(f"/api/orders/{order_id}/status?new_status=CONFIRMED")
        assert patch_res.status_code == 200
        assert patch_res.json()["status"] == "CONFIRMED"

        # Cancel order
        cancel_res = client.patch(f"/api/orders/{order_id}/status?new_status=CANCELLED")
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "CANCELLED"

        # Verify stock was restored
        assert client.get(f"/api/products/{p1_id}").json()["stock_quantity"] == initial_stock

    def test_illegal_status_transition_fails(self, client: TestClient, seed_customer_and_product):
        cust_id = seed_customer_and_product["customer"].id
        p1_id = seed_customer_and_product["product1"].id

        res = client.post("/api/orders", json={
            "customer_id": cust_id,
            "items": [{"product_id": p1_id, "quantity": 1}]
        })
        order_id = res.json()["id"]

        # Illegal: PENDING to DELIVERED
        illegal_res = client.patch(f"/api/orders/{order_id}/status?new_status=DELIVERED")
        assert illegal_res.status_code == 400
        assert "Illegal state transition" in illegal_res.json()["detail"]

    def test_preview_order_pricing_endpoint(self, client: TestClient, seed_customer_and_product):
        cust_id = seed_customer_and_product["customer"].id
        p1_id = seed_customer_and_product["product1"].id  # unit price 120.0

        res = client.post(
            f"/api/orders/preview?customer_id={cust_id}&product_id={p1_id}&quantity=1&promo_code=SAVE20"
        )
        assert res.status_code == 200
        breakdown = res.json()
        assert breakdown["subtotal"] == 120.0
        assert breakdown["tier_discount_rate"] == 0.10
        assert breakdown["tier_discount_amount"] == 12.0
        assert breakdown["promo_discount_amount"] == 20.0

    def test_dashboard_and_reporting_endpoints(self, client: TestClient):
        dash_res = client.get("/api/dashboard")
        assert dash_res.status_code == 200
        assert dash_res.json()["project_name"] == "Test Suite That Survives Refactoring"

        tests_res = client.get("/api/tests")
        assert tests_res.status_code == 200
        assert tests_res.json()["summary"]["total"] >= 40

        regression_res = client.get("/api/regression")
        assert regression_res.status_code == 200
        assert regression_res.json()["bug_id"] == "REG-2026-001"

        refactor_res = client.get("/api/refactoring")
        assert refactor_res.status_code == 200
        assert "PricingEngine" in refactor_res.json()["improvements_achieved"][0]
