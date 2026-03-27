# Wish E-Commerce

Wish E-Commerce is a full-stack Flask web application for a fashion-focused online store. It includes a public storefront, authentication, cart and checkout flows, a customer profile area, and an admin back office for product, user, and order management.

## Overview

This project was built as a complete e-commerce workflow with both customer-facing and admin-facing features:

- Public storefront with product listing, categories, product details, and contact page
- Customer authentication with email/password and Google OAuth
- Password reset by email
- Cart management with quantity updates, size selection, and subtotal recalculation
- Checkout flow with shipping information and cash on delivery
- Profile page with personal information update and purchase history
- Admin dashboard with SQL-backed statistics
- Admin product management with image upload from the local computer
- Admin user management with role filtering
- Admin order status management
- Security features such as HTTPS redirect, logging, rate limiting, and custom error pages
- Selenium end-to-end tests for key user flows

## Tech Stack

- Backend: Flask
- Database: PostgreSQL with SQLAlchemy ORM
- Migrations: Flask-Migrate / Alembic
- Authentication: session-based auth + Google OAuth via Authlib
- Frontend: Jinja templates, Bootstrap, custom CSS, JavaScript
- Testing: Pytest + Selenium

## Main Features

### Storefront

- Home page with featured and new arrival products
- Categories page showing all products from the database
- Best sellers powered by real sales statistics from SQL queries
- Product detail page
- Responsive UI for shopping pages

### Authentication

- Register with email and password
- Login with email and password
- Google sign in / sign up
- Password reset link sent by email
- Strong password validation:
  - minimum 6 characters
  - at least one number
  - at least one special character

### Cart and Checkout

- Add to cart from listing pages
- Update quantities dynamically
- Remove individual items
- Clear the full cart
- Select product size before checkout
- Shipping form with JavaScript and backend validation
- Cash on delivery checkout flow
- Order creation with order items and shipping information stored in the database

### Customer Profile

- View and update personal information
- Logout from profile
- View purchase history
- View live order status from the database

### Admin Back Office

- Dedicated admin layout and navigation
- Admin dashboard with SQL-backed metrics
- Manage products:
  - create product
  - edit product
  - delete product
  - upload product images
  - validate product fields
  - prevent duplicate product names
- Manage users:
  - search users
  - filter admins/customers
  - promote or demote admin access
  - delete users
- Manage orders:
  - view recent orders
  - update order status

## Order Status Workflow

Orders support the following statuses:

- `Awaiting Shipment` (default)
- `Confirmed`
- `Processing`
- `Shipped`
- `In Transit`
- `Out for Delivery`
- `Delivered`

These statuses are editable from the admin side and automatically reflected in the customer profile.

## Security Features

- Forced HTTPS redirect outside local development
- Rate limiting using `Flask-Limiter`
- Request logging with rotating log files
- Custom `404 Not Found` page
- Custom `429 Too Many Requests` page
- Validation on both client side and server side for critical forms

## Project Structure

```text
Ecommerce_Flask/
|-- app/
|   |-- __init__.py
|   |-- models/
|   |-- routes/
|   |-- services/
|   |-- static/
|   `-- templates/
|-- migrations/
|   `-- versions/
|-- tests/
|   |-- conftest.py
|   |-- test_routes.py
|   `-- test_selenium.py
|-- .env.example
|-- pytest.ini
|-- requirements.txt
|-- run.py
`-- README.md
```

## Database Models

The application uses the following main entities:

- `User`
- `Product`
- `Cart`
- `CartItem`
- `Order`
- `OrderItem`
- `PurchaseHistory`

The schema is evolved through Alembic migrations stored in [`migrations/versions`](/c:/Users/Lenovo/Documents/Ecommerce_Flask/migrations/versions).

## Environment Variables

Create a `.env` file at the project root. You can copy the structure from [`.env.example`](/c:/Users/Lenovo/Documents/Ecommerce_Flask/.env.example).

Example:

```env
SECRET_KEY=dev-secret-key
SECURITY_PASSWORD_SALT=change-me
DATABASE_URL=postgresql://postgres:123456@localhost/ecommerce
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-google-client-secret
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USE_SSL=false
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=your-email@gmail.com
FORCE_HTTPS=true
RATELIMIT_STORAGE_URI=memory://
LOG_LEVEL=INFO
FLASK_SSL_ADHOC=true
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/minach19/wish_ecommerce.git
cd wish_ecommerce
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure the database

Create your PostgreSQL database, then set `DATABASE_URL` in `.env`.

### 5. Run migrations

```powershell
flask db upgrade
```

### 6. Start the application

```powershell
python run.py
```

If `FLASK_SSL_ADHOC=true`, the app starts with local HTTPS enabled and is typically available at:

```text
https://127.0.0.1:5000
```

## Deploying to Heroku

This project is prepared for Heroku with:

- [Procfile](/c:/Users/Lenovo/Documents/Ecommerce_Flask/Procfile)
- [wsgi.py](/c:/Users/Lenovo/Documents/Ecommerce_Flask/wsgi.py)
- [release_tasks.py](/c:/Users/Lenovo/Documents/Ecommerce_Flask/release_tasks.py)
- Gunicorn in [requirements.txt](/c:/Users/Lenovo/Documents/Ecommerce_Flask/requirements.txt)
- Python version pinned in [.python-version](/c:/Users/Lenovo/Documents/Ecommerce_Flask/.python-version)

Typical deployment steps:

```bash
heroku login
heroku create your-app-name
heroku addons:create heroku-postgresql:essential-0
heroku config:set SECRET_KEY=your-secret-key
heroku config:set SECURITY_PASSWORD_SALT=your-password-salt
heroku config:set FORCE_HTTPS=true
heroku config:set FLASK_SSL_ADHOC=false
git push heroku main
```

Optional config vars depending on your setup:

- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `MAIL_SERVER`
- `MAIL_PORT`
- `MAIL_USE_TLS`
- `MAIL_USE_SSL`
- `MAIL_USERNAME`
- `MAIL_PASSWORD`
- `MAIL_DEFAULT_SENDER`
- `RATELIMIT_STORAGE_URI`
- `LOG_LEVEL`

Because the app includes a `release` process in the `Procfile`, database migrations run automatically on each Heroku deploy.

## Admin Access

The application supports admin access through the `is_admin` flag on users. The back office is available at:

```text
/admin/dashboard
```

In the current app logic, accounts flagged as admin can access the full back office. If you need to create an admin manually, you can update the `is_admin` field in the database for a user.

## Google OAuth Setup

To enable Google sign in:

1. Create OAuth credentials in Google Cloud Console
2. Add your client ID and secret to `.env`
3. Register this callback URL exactly:

```text
http://127.0.0.1:5000/auth/google/callback
```

## Email Setup

Password reset emails use SMTP. For Gmail, configure:

```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USE_SSL=false
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-google-app-password
MAIL_DEFAULT_SENDER=your-email@gmail.com
```

## Logging

Logs are written to:

[`logs/app.log`](/c:/Users/Lenovo/Documents/Ecommerce_Flask/logs/app.log)

Useful PowerShell commands:

```powershell
Get-Content logs\app.log -Tail 50
Get-Content logs\app.log -Wait
```

The application logs:

- incoming requests
- 404 errors
- 429 rate limit events
- login attempts
- registration events
- checkout events

## Testing

### Unit and route tests

```powershell
venv\Scripts\python.exe -m pytest tests\test_routes.py -q
```

### Selenium end-to-end tests

Selenium tests are present in [test_selenium.py](/c:/Users/Lenovo/Documents/Ecommerce_Flask/tests/test_selenium.py).

Covered flows include:

- login page rendering
- login success flow
- register success flow
- add to cart from the UI

Run them with:

```powershell
$env:RUN_SELENIUM="1"
venv\Scripts\python.exe -m pytest tests\test_selenium.py -q
```

## Migrations Included

The project already includes migrations for:

- initial schema
- purchase history
- admin role flag
- order status
- shipping and payment fields
- card payment fields
- size on cart and order items

## Notes

- Local HTTPS uses Flask's adhoc SSL certificate for development
- Some uploaded product images are stored in `app/static/uploads/products`
- The repository currently contains generated folders such as `venv`, `logs`, and cache folders locally; these should usually be excluded from version control in production projects

## Future Improvements

- Dedicated admin orders page with pagination
- Better search on the storefront
- Payment gateway integration
- Automated CI for tests
- More Selenium coverage for checkout and admin workflows

## Author

Project repository:

[wish_ecommerce](https://github.com/minach19/wish_ecommerce)
