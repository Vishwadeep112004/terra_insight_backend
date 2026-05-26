# 🌐 PortPulse Inventory Dashboard Backend API

A production-ready, high-performance Django REST Framework (DRF) backend for a logistics inventory and demand monitoring dashboard. This system serves secure, structured REST API endpoints to drive interactive frontend dashboards, with built-in JWT authentication, robust input validations, and category-wise weekly trends.

---

## 🛠️ Tech Stack & Architecture

| Layer | Component | Details |
| :--- | :--- | :--- |
| **Language** | Python 3.11.x | Modern Python features and type-hinted helpers |
| **Backend Framework** | Django 5.x | High-reliability, robust ORM & secure-by-default design |
| **REST Toolkit** | Django REST Framework | Clean serializers, custom permission handlers, and consistent API envelopes |
| **Authentication** | SimpleJWT (JWT Bearer) | Token rotation, secure login/registration flows, 8hr token lifespan |
| **CORS Policy** | Django Cors Headers | Restrictive cross-origin access configured for local React dashboards |
| **Database** | SQLite3 | Production-ready schema design, swap-ready for PostgreSQL |

---

## 📂 Project Structure

```
terra_Internship_Project/
├── manage.py                   # Administrative task CLI
├── db.sqlite3                  # Local database file
├── portpulse_backend/          # Project Root Configuration
│   ├── asgi.py
│   ├── settings.py             # Security, JWT, CORS, and DRF config
│   ├── urls.py                 # Core routing system
│   └── wsgi.py
├── inventory/                  # Core Logistics Application
│   ├── admin.py                # Specialized Admin Panel configurations
│   ├── apps.py
│   ├── models.py               # StockEntry database model and constraints
│   ├── permissions.py          # DRF custom permission classes
│   ├── serializers.py          # Input validation, format converters, and uniqueness validators
│   ├── tests.py                # 42 comprehensive API test cases
│   ├── urls.py                 # Application routing namespaces
│   ├── utils.py                # Normalizers, exception wrappers, and success envelopes
│   └── migrations/             # Auto-generated database migration files
└── venv/                       # Local Python virtual environment
```

---

## 🚀 Setup & Execution

Follow these step-by-step instructions to get the backend dev server up and running on your local machine.

### 1. Activate the Virtual Environment
Activate the local project virtual environment from the project root:
```bash
source venv/bin/activate
```

### 2. Install Project Dependencies
Ensure all backend packages are fully installed and updated:
```bash
pip install django djangorestframework djangorestframework-simplejwt django-cors-headers
```

### 3. Run Schema Migrations
Apply database migrations to set up the relational schema:
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create an Admin Superuser
Create an administrative account to browse and test the database via Django Admin Panel:
```bash
python manage.py createsuperuser
```

### 5. Start the Development Server
Launch the local Uvicorn/WSGI development server:
```bash
python manage.py runserver
```
* The API will be live at: **`http://127.0.0.1:8000/`**
* The Admin Dashboard will be live at: **`http://127.0.0.1:8000/admin/`**

### 6. Run the Test Suite
Verify that all 42 automated tests are fully passing:
```bash
python manage.py test inventory --verbosity=2
```

---

## 🔒 Security & CORS Configurations

> [!IMPORTANT]
> - **JWT Authentication:** Protected endpoints require the standard `Authorization: Bearer <access_token>` header in HTTP requests.
> - **Access Token Expiry:** 8 hours
> - **Refresh Token Expiry:** 7 days
> - **CORS Origins:** Allowed origins are locked to `http://localhost:5173` and `http://127.0.0.1:5173` to safely serve standard React + Vite frontend setups.

---

## 📡 REST API Endpoint Contracts

All resource endpoints are prefixed with `/api/`.

### 🔐 Authentication

#### `POST /api/auth/register/`
Create a new user profile. Returns full JWT access & refresh tokens on success.
* **Payload:**
  ```json
  {
    "username": "john_doe",
    "email": "john@example.com",
    "password": "SecurePassword123!",
    "password2": "SecurePassword123!",
    "first_name": "John",
    "last_name": "Doe"
  }
  ```

#### `POST /api/auth/login/`
Exchange user credentials (supports username OR email lookup) for a valid JWT.
* **Payload:**
  ```json
  {
    "username": "john_doe",
    "password": "SecurePassword123!"
  }
  ```

#### `GET /api/auth/profile/`
Get details of the currently authenticated user. Requires valid JWT header.

---

### 📦 Stock Inventory

#### `GET /api/entries/`
Fetch a list of stock entries. Supports flexible query filters:
* **Query Params:**
  * `warehouse_id` (partial search)
  * `category` (exact choice filter)
  * `region` (exact choice filter)
  * `week_number` (integer 1-52)
  * `status` (`active` / `paused` / `discontinued`)
  * `min_quantity` (minimum threshold search)
  * `search` (global search across item, warehouse, and recorder)
  * `ordering` (e.g., `-quantity`, `week_number`, `created_at`)

#### `POST /api/entries/`
Log a new stock entry into a warehouse.
* **Payload:**
  ```json
  {
    "warehouse_id": "WH-NORTH",
    "category": "Electronics",
    "item_name": "Smart Hub",
    "region": "North",
    "week_number": 12,
    "quantity": 150,
    "target": 300,
    "unit": "units",
    "status": "active",
    "recorded_by": "operator_1"
  }
  ```

#### `DELETE /api/entries/<id>/`
Permanently delete an inventory record by ID.

---

### 📊 Summary & Demand Analysis

#### `GET /api/summary/`
Retrieve aggregated category totals per week. Supports optional filters like `warehouse_id` and `week_number`.

#### `GET /api/dashboard/stats/`
High-level structural KPIs for dashboard overview cards (total items count, active items, paused items, discontinued, total accumulated quantity, and categories count).

#### `GET /api/dashboard/trends/`
Weekly supply levels and fulfillment statistics sorted chronologically for analytical line/bar charts.
# terra_insight_backend
