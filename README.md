# Test Suite That Survives Refactoring

**AgenticX AI Internship — Project 1**

A clean, modular e-commerce order management system demonstrating test resilience, layered domain architecture, in-memory database integration, and high test coverage.

---

## 1. Overview

This project implements an end-to-end Order Management System with a FastAPI backend and a React + TypeScript + Vite frontend. It is engineered around the principle that **automated tests should verify observable behavioral contracts rather than coupling to internal implementation details**, allowing the underlying codebase to be refactored safely without breaking the test suite.

---

## 2. Problem Statement

In many software projects, test suites are tightly coupled to internal implementation details (e.g., private helper methods, specific SQL queries, or mocked internal state). When developers refactor code to improve architecture, performance, or maintainability, brittle tests fail even though the system's external behavior remains correct—leading to wasted engineering effort and reduced confidence in refactoring.

---

## 3. Project Objectives

- Design a **layered domain architecture** separating HTTP controllers, business orchestration, domain engines, and data access.
- Build a **refactoring-resilient test suite** covering unit, integration, and regression layers.
- Enforce a **70% minimum service-layer test coverage gate** in CI.
- Guard against **regression bugs** (such as compounding promotional discount ordering bugs, `REG-2026-001`).
- Provide an **interactive web dashboard** for managing customers, products, and orders.

---

## 4. Technology Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy, Pydantic, Uvicorn
- **Testing & Quality**: Pytest, `pytest-cov`, FastAPI `TestClient`, in-memory SQLite (`sqlite:///:memory:`)
- **Frontend**: React, TypeScript, Vite, Lucide Icons
- **CI/CD**: GitHub Actions (`.github/workflows/tests.yml`)

---

## 5. Project Folder Structure

```text
Test_suite_survive_refactoring/
├── .github/
│   └── workflows/
│       └── tests.yml                  # CI pipeline (backend tests + frontend build)
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── endpoints.py           # HTTP route controllers & status mappings
│   │   ├── core/
│   │   │   ├── config.py              # Application configuration
│   │   │   ├── database.py            # SQLAlchemy engine & session management
│   │   │   └── exceptions.py          # Domain-specific exceptions
│   │   ├── models/
│   │   │   └── order.py               # Declarative SQLAlchemy models
│   │   ├── repositories/
│   │   │   └── order_repository.py    # Data access & atomic stock updates
│   │   ├── schemas/
│   │   │   └── order.py               # Pydantic request/response contracts
│   │   ├── services/
│   │   │   ├── order_service.py       # Order orchestration service
│   │   │   ├── order_validator.py     # Business rule & state transition validation
│   │   │   └── pricing_engine.py      # Tier discounts, promos, shipping, and tax
│   │   └── main.py                    # FastAPI application entrypoint
│   ├── tests/
│   │   ├── conftest.py                # Shared fixtures & in-memory DB setup
│   │   ├── integration/
│   │   │   ├── test_api_flow.py       # End-to-end API & DB integration tests
│   │   │   └── test_database_wiring.py# Repository & schema persistence tests
│   │   ├── regression/
│   │   │   └── test_pricing_regression.py # Regression guards (REG-2026-001)
│   │   └── unit/
│   │       ├── test_order_service.py  # OrderService unit tests
│   │       ├── test_order_validator.py# OrderValidator unit tests
│   │       └── test_pricing_engine.py # PricingEngine unit tests
│   └── requirements.txt               # Python dependencies
├── docs/
│   └── REFACTORING_NOTES.md           # Architecture & refactoring documentation
├── frontend/
│   ├── src/                           # React + TypeScript dashboard source
│   ├── index.html
│   ├── package.json
│   └── vite.config.ts
├── .gitignore
├── pytest.ini                         # Pytest & coverage configuration
└── README.md
```

---

## 6. Features and Architecture

```text
frontend/ (React + TypeScript + Vite)
       │ HTTP / REST
       ▼
backend/app/
├── api/             # HTTP route controllers & status mappings
├── services/        # OrderService, PricingEngine, OrderValidator
├── repositories/    # SQLAlchemy data access & atomic stock queries
├── models/          # Declarative database entities
├── schemas/         # Pydantic validation & response contracts
└── core/            # Configuration, database engine, domain exceptions
```

- **Customer & Product Management**: Create and inspect customers (with loyalty tiers: `STANDARD`, `SILVER`, `GOLD`, `PLATINUM`) and products with inventory tracking.
- **Order Orchestration**: Atomic inventory deduction on order creation, status progression validation, and automatic inventory restoration on cancellation.
- **Pricing Engine**: Deterministic calculation of subtotals, customer tier discounts, promotional codes (including `FREESHIP`), shipping fees, and taxes.
- **Interactive Dashboard**: Futuristic Blue Liquid Glass UI for interacting with the API.

---

## 7. Installation Instructions

### Prerequisites
- Python 3.11+ (CI runs on Python 3.12)
- Node.js 20+ and npm

### Clone the Repository
```bash
git clone https://github.com/vkprabha398-pixel/Test_suite_survive_refactoring.git
cd Test_suite_survive_refactoring
```

### Backend Dependencies
```bash
pip install -r backend/requirements.txt
```

### Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

---

## 8. How to Run the Backend

From the project root:
```bash
uvicorn backend.app.main:app --reload --port 8000
```
The API will be available at `http://localhost:8000` (interactive Swagger docs at `http://localhost:8000/docs`).

---

## 9. How to Run the Frontend

From the `frontend/` directory:
```bash
cd frontend
npm run dev
```
The interactive dashboard will be available at `http://localhost:5173`.

To create a production build:
```bash
cd frontend
npm run build
```

---

## 10. How to Execute Tests

Run the full test suite from the project root:
```bash
python -m pytest
```

Run with coverage reporting and the 70% minimum threshold check:
```bash
python -m pytest --cov=backend/app/services --cov-report=term-missing --cov-fail-under=70
```

---

## 11. Test Coverage

Verified results from running `python -m pytest --cov=backend/app/services --cov-report=term-missing --cov-fail-under=70`:

- **Total Tests**: **49 passed** (34 unit, 12 integration, 3 regression)
- **Service Layer Coverage**: **98.27%** (Required minimum: **70.0%**)
  - `backend/app/services/__init__.py`: 100%
  - `backend/app/services/order_service.py`: 96%
  - `backend/app/services/order_validator.py`: 100%
  - `backend/app/services/pricing_engine.py`: 100%

---

## 12. GitHub Actions / CI

The repository includes a GitHub Actions workflow at [`.github/workflows/tests.yml`](.github/workflows/tests.yml) that runs on every push and pull request to `main` or `master`:

1. **`backend-tests`**: Sets up Python 3.12, installs `backend/requirements.txt`, runs `pytest` with `--cov-fail-under=70`, and uploads the HTML coverage report as a workflow artifact.
2. **`frontend-build`**: Sets up Node.js 20, runs `npm ci`, and executes `npm run build` (`tsc -b && vite build`).

---

## Documentation

- [Refactoring Notes](docs/REFACTORING_NOTES.md)
