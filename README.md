# Credit Approval System

A comprehensive Django REST Framework-based credit approval system that evaluates loan eligibility based on credit scores calculated from historical loan data.

## Features

- **Customer Management**: Register and manage customers with automatic approval limit calculation
- **Credit Score Calculation**: Dynamic credit score based on:
  - Past loans paid on time
  - Number of loans taken
  - Loan activity in current year
  - Total loan approved volume
- **Loan Eligibility Checking**: Evaluate loan requests with intelligent interest rate correction
- **Loan Creation**: Create loans with monthly EMI calculation using compound interest
- **Loan Viewing**: View individual loans or all loans for a customer
- **Background Data Ingestion**: Import customer and loan data from Excel files using Celery
- **Dockerized**: Full Docker Compose setup with PostgreSQL, Redis, and Celery workers

## Tech Stack

- **Backend**: Django 4.2+ with Django REST Framework
- **Database**: PostgreSQL
- **Cache & Message Broker**: Redis
- **Background Tasks**: Celery
- **Containerization**: Docker & Docker Compose

## Setup Instructions

### Prerequisites

- Docker and Docker Compose installed
- Git for version control

### Installation & Running

1. **Clone the repository**
   ```bash
   git clone https://github.com/Saquibs7/credit-approval-system.git
   cd credit-approval-system
   ```

2. **Build and start containers**
   ```bash
   docker-compose up --build
   ```

   This will:
   - Start PostgreSQL database
   - Start Redis server
   - Run Django migrations
   - Start Django development server on port 8000
   - Start Celery worker for background tasks
   - Start Celery Beat for scheduling

3. **Ingest data (optional - after containers are running)**
   ```bash
   docker-compose exec web python backend/manage.py ingest_data
   ```

   Or asynchronously:
   ```bash
   docker-compose exec web python backend/manage.py ingest_data --async
   ```

## API Endpoints

### 1. Register Customer
**POST** `/api/register`

Request body:
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 30,
  "monthly_salary": 50000,
  "phone_number": "1234567890"
}
```

Response (201 Created):
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_salary": 50000,
  "approved_limit": 1800000,
  "phone_number": "1234567890"
}
```

### 2. Check Loan Eligibility
**POST** `/api/check-eligibility`

Request body:
```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10,
  "tenure": 12
}
```

Response (200 OK):
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10,
  "corrected_interest_rate": 10,
  "tenure": 12,
  "monthly_installment": 43084.50
}
```

### 3. Create Loan
**POST** `/api/create-loan`

Request body:
```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 10,
  "tenure": 12
}
```

Response (200 OK):
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 43084.50
}
```

### 4. View Loan Details
**GET** `/api/view-loan/<loan_id>`

Response (200 OK):
```json
{
  "loan_id": 1,
  "customer": {
    "customer_id": 1,
    "name": "John Doe",
    "age": 30,
    "monthly_salary": 50000,
    "approved_limit": 1800000,
    "phone_number": "1234567890"
  },
  "loan_amount": 500000,
  "interest_rate": 10,
  "monthly_installment": 43084.50,
  "tenure": 12,
  "is_approved": true
}
```

### 5. View Customer Loans
**GET** `/api/view-loans/?customer_id=1`

Response (200 OK):
```json
[
  {
    "loan_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10,
    "monthly_installment": 43084.50,
    "tenure": 12,
    "repayments_left": 12
  }
]
```

## Credit Score Calculation

The credit score (out of 100) is calculated based on:

1. **Past Loans Paid On Time** (max 30 points)
   - Ratio of completed loans to total loans

2. **Number of Loans Taken** (max 20 points)
   - Encourages multiple successful loan relationships

3. **Loan Activity in Current Year** (max 25 points)
   - Recent loan activity indicates active credit usage

4. **Loan Approved Volume** (max 25 points)
   - Total loan amount normalized against approved limit

Special case: If sum of current loans > approved limit, score = 0

## Loan Approval Rules

| Credit Score | Condition | Action |
|---|---|---|
| > 50 | Any interest rate | Approve |
| 30-50 | Interest rate ≥ 12% | Approve |
| 30-50 | Interest rate < 12% | Approve with corrected rate 12% |
| 10-30 | Interest rate ≥ 16% | Approve |
| 10-30 | Interest rate < 16% | Approve with corrected rate 16% |
| ≤ 10 | Any condition | Reject |
| - | Monthly EMI > 50% of salary | Reject |

## Database Models

### Customer
- `customer_id`: Primary key
- `first_name`: Customer's first name
- `last_name`: Customer's last name
- `age`: Age (minimum 18)
- `phone_number`: Unique phone number
- `monthly_salary`: Monthly income
- `approved_limit`: Approved credit limit (36 * monthly_salary, rounded to nearest lakh)
- `current_debt`: Current outstanding debt
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

### Loan
- `loan_id`: Primary key
- `customer`: Foreign key to Customer
- `loan_amount`: Principal amount
- `interest_rate`: Annual interest rate (%)
- `tenure`: Loan duration in months
- `monthly_installment`: EMI calculated amount
- `emis_paid_on_time`: Number of on-time EMI payments
- `emis_paid`: Total EMIs paid
- `start_date`: Loan start date
- `end_date`: Loan end date
- `is_active`: Whether loan is active
- `is_approved`: Whether loan was approved
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

## Background Tasks

### Data Ingestion
Two Excel files are provided:
- `customer_data.xlsx`: Customer information
- `loan_data.xlsx`: Historical loan data

These are processed asynchronously by Celery workers.

## Error Handling

All API endpoints include proper error handling with meaningful error messages:

- **400 Bad Request**: Invalid input data
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server-side errors

Response format for errors:
```json
{
  "success": false,
  "errors": "Error description"
}
```

## Development

### Running Tests
```bash
docker-compose exec web python backend/manage.py test
```

### Django Admin
Access at `http://localhost:8000/admin`

### Database Migrations
```bash
docker-compose exec web python backend/manage.py makemigrations
docker-compose exec web python backend/manage.py migrate
```

### Celery Tasks
View tasks in Redis:
```bash
docker-compose exec redis redis-cli
```

## Production Considerations

1. Update `SECRET_KEY` in settings
2. Set `DEBUG=False` in production
3. Configure proper `ALLOWED_HOSTS`
4. Use environment variables for sensitive data
5. Set up SSL/TLS
6. Configure proper logging
7. Use Gunicorn with multiple workers
8. Set up monitoring and alerting

## File Structure

```
credit-approval-system/
├── backend/
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── dev.py
│   │   │   └── prod.py
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   ├── asgi.py
│   │   ├── celery.py
│   │   └── manage.py
├── apps/
│   ├── customers/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   └── apps.py
│   ├── loans/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── serializers.py
│   │   ├── services/
│   │   │   └── credit_score_service.py
│   │   └── apps.py
│   ├── common/
│   │   ├── tasks.py
│   │   ├── exceptions.py
│   │   ├── management/
│   │   │   └── commands/
│   │   │       └── ingest_data.py
│   │   └── apps.py
│   └── api_urls.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env
└── README.md
```
// here i am pasting this if you face any migration issue you need to migrate each individual table
Migrations for 'customers':
  /app/apps/customers/migrations/0001_initial.py
    - Create model Customer
root@f5c05cb185c2:/app/backend# python manage.py migrate
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, customers, sessions
Running migrations:
  Applying customers.0001_initial... OK
root@f5c05cb185c2:/app/backend# python manage.py makemigrations loans
Migrations for 'loans':
  /app/apps/loans/migrations/0001_initial.py
    - Create model Loan
root@f5c05cb185c2:/app/backend# python manage.py makemigrations loans
No changes detected in app 'loans'
root@f5c05cb185c2:/app/backend# python manage.py migrate
Operations to perform:
  Apply all migrations: admin, auth, contenttypes, customers, loans, sessions
Running migrations:
  Applying loans.0001_initial... OK