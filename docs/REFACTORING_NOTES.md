# Architectural Refactoring Documentation
## Project: Test Suite That Survives Refactoring (AgenticX AI Internship Project 1)

### 1. Executive Summary
This document provides a comprehensive record of the architectural refactoring operation conducted on the Order Management Domain service layer. The primary architectural objective was: **"Write tests that break when behaviour breaks, not when code moves."**

Prior to refactoring, business calculations, schema validation, promo code resolution, and SQLite database transactions were tightly intertwined inside a monolithic service class. Following refactoring, the system was decoupled into pure deterministic calculation engines, discrete domain validators, and an orchestration service utilizing Dependency Injection.

**All 49 unit, integration, and regression tests remained 100% green without modifying a single assertion, verifying that observable behavior, API contracts, and validation semantics were fully preserved.**

---

### 2. Baseline Architecture & Identified Problems

#### Original Implementation: Monolithic Service Pattern
In the initial prototype, `OrderService` directly handled:
1. SQL query execution via raw sessions.
2. Percentage-based customer tier discount mathematics.
3. Promotional code deduction and boundary checks.
4. Shipping threshold logic ($100 free shipping vs $15 standard shipping).
5. State transition permissions (PENDING -> CONFIRMED -> PROCESSING -> SHIPPED -> DELIVERED / CANCELLED).
6. Inventory deductions and rollback restocks.

#### Architectural Flaws Identified:
- **Tight Coupling to Database**: Business rules could not be unit tested in isolation without initializing database sessions or creating complex database mocks.
- **High Cyclomatic Complexity**: Nested conditionals for tier discounts, promo bounds, and state machine transitions increased cognitive load and the likelihood of regressions.
- **Fragile Tests**: Any refactor to database tables threatened to break calculation tests, violating the core assignment requirement.

---

### 3. Refactoring Strategy & Operation

To resolve these defects while preserving all observable public behavior, the following refactoring operations were performed:

#### A. Extraction of Pure `PricingEngine` (`backend/app/services/pricing_engine.py`)
- Created a deterministic calculation engine containing pure static and class methods:
  - `calculate_subtotal(items)`
  - `calculate_tier_discount(subtotal, tier)`
  - `calculate_promo_discount(promo_code, subtotal)`
  - `calculate_shipping(discounted_subtotal, promo_code)`
  - `calculate_tax(taxable_amount, tax_rate)`
  - `compute_pricing_breakdown(...)`
- **Zero External Dependencies**: Operates strictly on standard Python data structures (`float`, `int`, `tuple`, `str`, `Enum`).
- **100% Testable in Isolation**: Executes in milliseconds with no database, mocking, or network dependencies.

#### B. Extraction of Domain `OrderValidator` (`backend/app/services/order_validator.py`)
- Encapsulated input validation rules, line-item constraints, inventory boundary checks, and finite-state machine transitions:
  - `validate_order_items(items)`: Enforces positive quantities and rejects duplicate product IDs.
  - `validate_inventory(items, products_by_id)`: Checks active product status and sufficient stock levels.
  - `validate_status_transition(current_status, new_status)`: Validates allowable lifecycle transitions and idempotency.

#### C. Orchestration Service Decoupling (`backend/app/services/order_service.py`)
- `OrderService` was refactored into a high-level orchestrator.
- Utilizes Dependency Injection for `OrderRepository`, `PricingEngine`, and `OrderValidator`.
- Coordinates validation, pricing calculation, atomic inventory changes, and entity creation.

---

### 4. Files Changed

| File Path | Nature of Modification | Responsibilities |
| :--- | :--- | :--- |
| `backend/app/services/pricing_engine.py` | **New Extraction** | Pure mathematical & discount calculation engine |
| `backend/app/services/order_validator.py` | **New Extraction** | Domain validation & state machine enforcement |
| `backend/app/services/order_service.py` | **Refactored** | High-level orchestrator using Dependency Injection |
| `backend/app/repositories/order_repository.py` | **Preserved** | Encapsulated SQLAlchemy queries & database operations |
| `backend/app/api/endpoints.py` | **Preserved** | FastAPI routes and HTTP status code mappings |

---

### 5. Observable Behavior Preservation Strategy

To guarantee that internal code improvements did not alter user-observable behavior:
1. **Public API Immutability**: All HTTP endpoint routes (`POST /api/orders`, `POST /api/orders/preview`, `PATCH /api/orders/{id}/status`, `GET /health`), request payloads, and response JSON models were maintained identically.
2. **Deterministic Rounding**: All calculations round financial amounts to two decimal places (`round(val, 2)`).
3. **Identical Error Semantics**: Domain errors continue to throw specific exceptions (`ResourceNotFoundError`, `InsufficientStockError`, `InvalidPromoCodeError`, `InvalidOrderStatusTransitionError`, `ValidationRuleError`) translating to exact HTTP 400 and 404 status codes.

---

### 6. Test Suite Execution & Verification Evidence

#### Test Results Baseline vs Post-Refactor:
- **Baseline Test Suite**: 49 tests passing (0 failures).
- **Post-Refactor Test Suite**: 49 tests passing (0 failures).
- **Service Layer Test Coverage**: **98.16%** (Minimum required: 70.0%).

```text
=============================== tests coverage ================================
Name                                      Stmts   Miss  Cover   Missing
-----------------------------------------------------------------------
backend\app\services\__init__.py              4      0   100%
backend\app\services\order_service.py        71      3    96%   49, 126, 142
backend\app\services\order_validator.py      34      0   100%
backend\app\services\pricing_engine.py       54      0   100%
-----------------------------------------------------------------------
TOTAL                                       163      3    98%
Required test coverage of 70% reached. Total coverage: 98.16%
======================= 49 passed, 14 warnings in 0.80s =======================
```

---

### 7. Regression Test Preservation: Bug REG-2026-001

A critical regression test was permanently preserved in `backend/tests/regression/test_pricing_regression.py`.

- **Bug Identified**: Early development had promotional discounts deducted before tier discounts were computed on the gross subtotal. For a Gold customer (10% discount) applying a $20 promo (`SAVE20`) on a $100 order:
  - *Buggy calculation*: ($100 - $20) * 10% = $80 * 0.10 = $8.00 tier discount. Total discount: $28.00 (Customer was shortchanged $2.00).
  - *Correct business rule*: 10% of gross $100 = $10.00 tier discount. Promo discount: $20.00. Total discount: $30.00. Discounted subtotal: $70.00.
- **Evidence**:
  - Buggy code failed: `AssertionError: 28.0 != 30.0`.
  - Fixed code passed: `test_promo_and_tier_compounding_order PASSED`.
- **Status**: The test permanently remains in the test suite to guard against future compounding inversions.

---

### 8. Architectural Verdict
The refactoring successfully demonstrated that **tests written against behavioral contracts survive internal code movements and modularization**.
