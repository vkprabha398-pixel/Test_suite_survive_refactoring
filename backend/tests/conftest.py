"""
Pytest Fixtures for Integration and Database Testing.
Uses an isolated SQLite in-memory database with fresh schema creation for each test function.
"""
import pytest
from typing import Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from backend.app.models.order import Base, Customer, Product, CustomerTier
from backend.app.core.database import get_db
from backend.app.main import app

# Isolated In-Memory SQLite Database with StaticPool so all connections share the same memory DB
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    # Fresh schema for every test
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def seed_customer_and_product(db_session: Session):
    customer = Customer(
        name="John Doe",
        email="john.doe@example.com",
        tier=CustomerTier.GOLD
    )
    product1 = Product(
        sku="TECH-001",
        name="Mechanical Keyboard",
        unit_price=120.0,
        stock_quantity=15,
        is_active=True
    )
    product2 = Product(
        sku="TECH-002",
        name="Wireless Gaming Mouse",
        unit_price=60.0,
        stock_quantity=20,
        is_active=True
    )
    db_session.add_all([customer, product1, product2])
    db_session.commit()
    db_session.refresh(customer)
    db_session.refresh(product1)
    db_session.refresh(product2)

    return {
        "customer": customer,
        "product1": product1,
        "product2": product2
    }
