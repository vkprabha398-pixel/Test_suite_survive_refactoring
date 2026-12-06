from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.order import Customer, Product, Order, OrderItem, OrderStatus

class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    # Customer queries
    def get_customer(self, customer_id: int) -> Optional[Customer]:
        return self.db.query(Customer).filter(Customer.id == customer_id).first()

    def create_customer(self, customer: Customer) -> Customer:
        self.db.add(customer)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    # Product queries
    def get_product(self, product_id: int) -> Optional[Product]:
        return self.db.query(Product).filter(Product.id == product_id).first()

    def get_products_by_ids(self, product_ids: List[int]) -> List[Product]:
        return self.db.query(Product).filter(Product.id.in_(product_ids)).all()

    def create_product(self, product: Product) -> Product:
        self.db.add(product)
        self.db.commit()
        self.db.refresh(product)
        return product

    def update_product_stock(self, product_id: int, quantity_delta: int) -> Product:
        product = self.get_product(product_id)
        if product:
            product.stock_quantity += quantity_delta
            self.db.commit()
            self.db.refresh(product)
        return product

    # Order queries
    def get_order(self, order_id: int) -> Optional[Order]:
        return self.db.query(Order).filter(Order.id == order_id).first()

    def list_orders(self, limit: int = 50, skip: int = 0) -> List[Order]:
        return self.db.query(Order).order_by(Order.created_at.desc()).offset(skip).limit(limit).all()

    def create_order(self, order: Order) -> Order:
        self.db.add(order)
        self.db.commit()
        self.db.refresh(order)
        return order

    def update_order_status(self, order_id: int, new_status: OrderStatus) -> Optional[Order]:
        order = self.get_order(order_id)
        if order:
            order.status = new_status
            self.db.commit()
            self.db.refresh(order)
        return order
