# Quick Start Guide - Credit Approval System

## Prerequisites
- Docker and Docker Compose installed on your system
- Git for cloning the repository

## Getting Started in 3 Steps

### 1. Clone and Navigate
```bash
cd credit-approval-system
```

### 2. Start the Application
```bash
docker-compose up --build
```

The application will automatically:
- Create PostgreSQL database
- Run Django migrations
- Start the web server on `http://localhost:8000`
- Start Celery worker and beat scheduler
- Start Redis server

### 3. Initialize Data (Optional)
In a new terminal:
```bash
docker-compose exec web python backend/manage.py ingest_data
```

This will load customer and loan data from Excel files.

## Testing the API

### 1. Register a Customer
```bash
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "last_name": "Doe",
    "age": 30,
    "monthly_salary": 50000,
    "phone_number": "9876543210"
  }'
```

Expected Response:
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 30,
  "monthly_salary": 50000,
  "approved_limit": 1800000,
  "phone_number": "9876543210"
}
```

### 2. Check Loan Eligibility
```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10,
    "tenure": 12
  }'
```

Expected Response:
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

### 3. Create a Loan
```bash
curl -X POST http://localhost:8000/api/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10,
    "tenure": 12
  }'
```

Expected Response:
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
```bash
curl http://localhost:8000/api/view-loan/1
```

### 5. View All Customer Loans
```bash
curl "http://localhost:8000/api/view-loans/?customer_id=1"
```

## Admin Panel
Access Django admin at: `http://localhost:8000/admin`

## Stopping the Application
```bash
docker-compose down
```

## Troubleshooting

### Database Connection Issues
If you see database connection errors:
```bash
docker-compose down -v
docker-compose up --build
```

### Check Service Status
```bash
docker-compose ps
```

### View Logs
```bash
docker-compose logs -f web        # Django
docker-compose logs -f celery     # Celery Worker
docker-compose logs -f db         # Database
```

### Access Database Shell
```bash
docker-compose exec db psql -U credit_user -d credit_approval_db
```

### Clear Database
```bash
docker-compose exec web python backend/manage.py flush --no-input
```

## API Documentation

### Key Endpoints
- `POST /api/register` - Register new customer
- `POST /api/check-eligibility` - Check loan eligibility
- `POST /api/create-loan` - Create a new loan
- `GET /api/view-loan/<loan_id>` - View loan details
- `GET /api/view-loans/?customer_id=<id>` - View all loans for customer

For detailed API documentation, see [README.md](./README.md)

## Development Tips

### Make Django Migrations
```bash
docker-compose exec web python backend/manage.py makemigrations
docker-compose exec web python backend/manage.py migrate
```

### Create Superuser
```bash
docker-compose exec web python backend/manage.py createsuperuser
```

### Run Tests
```bash
docker-compose exec web python backend/manage.py test
```

### Django Shell
```bash
docker-compose exec web python backend/manage.py shell
```

## Production Deployment

For production deployment:
1. Set `DEBUG=False` in settings
2. Update `ALLOWED_HOSTS` with your domain
3. Use environment variables for secrets
4. Set up SSL/TLS certificates
5. Configure proper logging
6. Use production-grade database backups
7. Monitor application with tools like Sentry or New Relic

See [README.md](./README.md) for more details.
