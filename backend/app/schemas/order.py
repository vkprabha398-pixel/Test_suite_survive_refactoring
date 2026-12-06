from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict
from backend.app.models.order import OrderStatus, CustomerTier

class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., max_length=150)
    tier: CustomerTier = CustomerTier.STANDARD

class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    tier: CustomerTier
    created_at: datetime

class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=2, max_length=150)
    unit_price: float = Field(..., gt=0.0)
    stock_quantity: int = Field(..., ge=0)

class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sku: str
    name: str
    unit_price: float
    stock_quantity: int
    is_active: bool

class OrderItemCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)

class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    quantity: int
    unit_price: float
    total_price: float

class OrderCreate(BaseModel):
    customer_id: int = Field(..., gt=0)
    items: List[OrderItemCreate] = Field(..., min_length=1)
    promo_code: Optional[str] = None
    notes: Optional[str] = None

class OrderPricingBreakdown(BaseModel):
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

class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    status: OrderStatus
    subtotal: float
    discount_amount: float
    tax_amount: float
    shipping_fee: float
    total_amount: float
    promo_code: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    items: List[OrderItemResponse] = []
