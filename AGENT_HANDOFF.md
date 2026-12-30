# DemandIQ - AI Agent Handoff Document

> **Last Updated:** 2024-12-30
> **Current Phase:** Week 1 (Foundation) - ~75% Complete
> **Next Agent Action:** Complete remaining Week 1 tasks, then proceed to Week 2

---

## Project Overview

**DemandIQ** is an AI-powered demand forecasting and inventory planning SaaS for small retailers and e-commerce businesses. Users upload sales history, and the system forecasts future demand and recommends reorder quantities.

**Full Specification:** See `DemandIQ_AI_Agent_Build_Specification.pdf` (26 pages)

---

## Technology Stack

| Layer | Technology | Status |
|-------|------------|--------|
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS | Shell created |
| Backend | Python 3.11 + FastAPI + Pydantic | ✅ Core complete |
| Database | PostgreSQL 16 | ✅ Schema ready |
| Cache/Queue | Redis 7 + Celery | ✅ Configured |
| Object Storage | MinIO (S3-compatible) | ✅ Configured |
| ML Model | LightGBM (CPU-first) | Not started |
| Containerization | Docker + Docker Compose | ✅ Complete |

---

## Project Structure

```
DemandIQ/
├── apps/
│   ├── api/                    # FastAPI Backend
│   │   ├── app/
│   │   │   ├── api/            # Route handlers
│   │   │   │   ├── deps.py     # Auth dependencies (CurrentUser, Tenant, RBAC)
│   │   │   │   └── routes/     # Endpoint modules
│   │   │   ├── core/           # Config, DB, Security, Logging
│   │   │   ├── models/         # SQLAlchemy ORM models (10 tables)
│   │   │   ├── schemas/        # Pydantic request/response models
│   │   │   ├── repositories/   # Data access layer (tenant-scoped)
│   │   │   ├── services/       # Business logic layer
│   │   │   └── workers/        # Celery tasks (placeholders)
│   │   └── main.py             # FastAPI app entry point
│   └── web/                    # React Frontend (shell only)
│       └── src/
├── ml/                         # ML pipeline (NOT STARTED)
├── alembic/                    # Database migrations
│   └── versions/
│       └── 20241230_000001_initial_schema.py  # ✅ All tables
├── tests/                      # (NOT CREATED YET)
├── docs/                       # (NOT CREATED YET)
├── docker-compose.yml          # ✅ All services defined
├── Dockerfile                  # ✅ Multi-stage build
├── pyproject.toml              # ✅ Python dependencies
└── .env.example                # ✅ Environment template
```

---

## Database Schema (Complete)

All 10 tables defined in migration `20241230_000001_initial_schema.py`:

| Table | Purpose | Key Relationships |
|-------|---------|-------------------|
| `tenants` | Workspace/isolation boundary | Has many members, products |
| `users` | User accounts | Has many tenant_memberships |
| `tenant_members` | User-tenant association with role | FK to tenants, users |
| `products` | SKU catalog per tenant | FK to tenant, has sales/forecasts |
| `sales_daily` | Historical sales observations | FK to product (tenant-scoped) |
| `forecast_runs` | Forecast job metadata | FK to tenant |
| `forecasts` | Individual forecast records | FK to run, product |
| `inventory_recommendations` | Reorder suggestions | FK to product, forecast_run |
| `import_jobs` | CSV import tracking | FK to tenant |
| `model_versions` | ML model registry | Standalone |

**Key Constraints:**
- `sales_daily`: Unique on `(tenant_id, product_id, COALESCE(store_id, '__ALL__'), sales_date)`
- `products`: Unique on `(tenant_id, sku)`
- All tenant-owned tables have `tenant_id` for isolation

---

## API Endpoints (Implemented)

### Authentication (`/api/v1/auth`)
| Method | Endpoint | Status | Description |
|--------|----------|--------|-------------|
| POST | `/register` | ✅ | Create user account |
| POST | `/login` | ✅ | Get access + refresh tokens |
| POST | `/refresh` | ✅ | Refresh access token |
| GET | `/me` | ✅ | Get current user info |

### Tenants (`/api/v1/tenants`)
| Method | Endpoint | Status | Description |
|--------|----------|--------|-------------|
| POST | `/` | ✅ | Create workspace (user becomes owner) |
| GET | `/` | ✅ | List user's workspaces |
| GET | `/current` | ✅ | Get current tenant context (requires X-Tenant-ID header) |
| PATCH | `/current` | ✅ | Update tenant (owner only) |
| GET | `/current/members` | ✅ | List members |
| POST | `/current/members` | ✅ | Add member (owner only) |
| PATCH | `/current/members/{id}` | ✅ | Update role (owner only) |
| DELETE | `/current/members/{id}` | ✅ | Remove member (owner only) |

### Products (`/api/v1/products`)
| Method | Endpoint | Status | Description |
|--------|----------|--------|-------------|
| GET | `/` | ✅ | List products (paginated) |
| POST | `/` | ✅ | Create product (analyst+) |
| GET | `/{id}` | ✅ | Get product |
| PATCH | `/{id}` | ✅ | Update product (analyst+) |
| DELETE | `/{id}` | ✅ | Deactivate product (analyst+) |
| GET | `/categories/` | ✅ | List distinct categories |

### Not Yet Implemented
- `POST /api/v1/imports/sales` - CSV upload
- `GET /api/v1/imports/{job_id}` - Import status
- `POST /api/v1/forecast-runs` - Generate forecasts
- `GET /api/v1/forecasts` - Query forecasts
- `GET /api/v1/recommendations` - Reorder recommendations

---

## Authentication & Authorization

### Auth Flow
1. User registers/logs in → receives `access_token` + `refresh_token`
2. Access token (JWT, 15 min expiry) sent in `Authorization: Bearer <token>`
3. Tenant context set via `X-Tenant-ID` header
4. Backend validates membership and role

### RBAC Roles
| Role | Products | Imports | Forecasts | Members |
|------|----------|---------|-----------|---------|
| `owner` | CRUD | ✅ | ✅ | Manage |
| `analyst` | CRUD | ✅ | ✅ | View |
| `viewer` | Read | View | View | View |

### Key Dependencies (in `apps/api/app/api/deps.py`)
- `CurrentUser` - Authenticated user from JWT
- `Tenant` - Tenant context from X-Tenant-ID header
- `OwnerOnly` - Requires owner role
- `AnalystOrOwner` - Requires analyst or owner role

---

## What's NOT Done Yet

### Week 1 Remaining (~25%)
1. **Frontend Auth Flow**
   - `apps/web/src/App.tsx` - Router setup
   - Login/Register pages
   - Auth state management (Zustand store)
   - Protected routes

2. **Unit Tests**
   - `tests/unit/test_auth.py`
   - `tests/unit/test_tenant_isolation.py`
   - `tests/integration/test_api.py`

3. **Documentation**
   - `README.md` - Setup instructions
   - `docs/architecture.md`

### Week 2: Data Ingestion
- CSV upload endpoint
- Import job processing (Celery task)
- Row-level validation
- Error reporting
- Object storage integration

### Week 3: Forecasting
- Feature engineering pipeline
- Seasonal naive baseline
- LightGBM model training
- Temporal backtesting

### Week 4: ML & Inventory
- Model evaluation metrics
- Reorder point calculation
- Safety stock formulas
- Recommendation generation

### Week 5: Dashboard
- Forecast visualization
- Product detail views
- Risk alerts
- Export functionality

### Week 6: Hardening
- Security tests
- CI/CD pipeline
- Deployment docs

---

## How to Run Locally

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start services
docker-compose up -d postgres redis minio minio-init

# 3. Run migrations
alembic upgrade head

# 4. Start API (development)
uvicorn apps.api.main:app --reload

# 5. Start frontend (in another terminal)
cd apps/web && npm install && npm run dev
```

---

## Key Files to Understand

| File | Purpose |
|------|---------|
| `apps/api/app/core/config.py` | All settings/environment variables |
| `apps/api/app/core/database.py` | SQLAlchemy async session setup |
| `apps/api/app/api/deps.py` | Auth & tenant injection dependencies |
| `apps/api/app/models/__init__.py` | All ORM model imports |
| `alembic/versions/20241230_*.py` | Complete DB schema |
| `docker-compose.yml` | All service definitions |

---

## Design Decisions Made

1. **Modular Monolith** - Single repo, separate API/worker processes
2. **Tenant Isolation** - `tenant_id` on all data, enforced in repositories
3. **Argon2id** - Password hashing (more secure than bcrypt)
4. **JWT Tokens** - 15 min access, 7 day refresh
5. **Soft Delete** - Products deactivated, not deleted
6. **Async SQLAlchemy** - Using psycopg3 async driver

---

## Next Steps for Continuing Agent

1. **Finish Week 1:**
   - Create `apps/web/src/App.tsx` with React Router
   - Add login/register pages
   - Create auth Zustand store
   - Write basic tests

2. **Then Week 2:**
   - Implement CSV import endpoint
   - Build import processing Celery task
   - Add validation logic per spec section 6.2-6.4

3. **Follow the spec:**
   - All requirements are in the PDF
   - Section 16.2 has the 6-week delivery plan
   - Section 17.4 has the final acceptance checklist

---

## Git Status

- **Remote:** https://github.com/Rimuru236/DemandIQ.git
- **Branch:** `main`
- **Last Commit:** `feat: Week 1 Foundation - Initial project setup`
- **Files:** 55 files, 4,106 lines
