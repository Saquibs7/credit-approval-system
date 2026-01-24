# API Examples - Credit Approval System

This document provides real-world examples for using the Credit Approval System API.

## Base URL
```
http://localhost:8000/api
```

## 1. Customer Registration

### Example 1: New Customer (Salaried Employee)
```bash
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Rahul",
    "last_name": "Kumar",
    "age": 28,
    "monthly_salary": 75000,
    "phone_number": "9876543210"
  }'
```

**Response (201 Created):**
```json
{
  "customer_id": 1,
  "name": "Rahul Kumar",
  "age": 28,
  "monthly_salary": 75000,
  "approved_limit": 2700000,
  "phone_number": "9876543210"
}
```

**Explanation:**
- Approved limit = 36 * 75000 = 2,700,000 (rounded to nearest lakh)
- This limit determines maximum borrowing capacity

---

### Example 2: Self-Employed Professional
```bash
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Priya",
    "last_name": "Sharma",
    "age": 35,
    "monthly_salary": 150000,
    "phone_number": "9988776655"
  }'
```

**Response:**
```json
{
  "customer_id": 2,
  "name": "Priya Sharma",
  "age": 35,
  "monthly_salary": 150000,
  "approved_limit": 5400000,
  "phone_number": "9988776655"
}
```

---

## 2. Check Loan Eligibility

### Example 1: High Credit Score Approval (No History)
New customer with moderate loan request:

```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10,
    "tenure": 24
  }'
```

**Response (200 OK):**
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 10,
  "corrected_interest_rate": 10,
  "tenure": 24,
  "monthly_installment": 22117.16
}
```

**Explanation:**
- Credit score: 50 (default for new customers)
- Since score > 50, any interest rate is approved
- EMI = 22,117.16 is less than 50% of salary (37,500)
- Loan is approved at requested rate

---

### Example 2: Interest Rate Correction (Score 30-50)
Customer with average credit history:

```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 800000,
    "interest_rate": 8,
    "tenure": 36
  }'
```

**Response:**
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 8,
  "corrected_interest_rate": 12,
  "tenure": 36,
  "monthly_installment": 26717.43
}
```

**Explanation:**
- Requested rate: 8% (below 12% minimum for this score range)
- Corrected to: 12% (minimum rate for score 30-50)
- Loan is approved with corrected rate

---

### Example 3: Rejection Due to Low Score
Customer with poor credit history:

```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 5,
    "loan_amount": 300000,
    "interest_rate": 18,
    "tenure": 12
  }'
```

**Response:**
```json
{
  "customer_id": 5,
  "approval": false,
  "interest_rate": 18,
  "corrected_interest_rate": 18,
  "tenure": 12,
  "monthly_installment": 26717.43
}
```

**Explanation:**
- Credit score: 8 (very poor)
- Score ≤ 10, so loan is rejected regardless of interest rate

---

### Example 4: Rejection Due to High EMI
Customer with existing loans:

```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 3,
    "loan_amount": 2000000,
    "interest_rate": 14,
    "tenure": 24
  }'
```

**Response:**
```json
{
  "customer_id": 3,
  "approval": false,
  "interest_rate": 14,
  "corrected_interest_rate": 14,
  "tenure": 24,
  "monthly_installment": 95234.67
}
```

**Explanation:**
- Requested EMI: 95,234.67
- Current EMIs: 40,000 (from existing loans)
- Total EMI: 135,234.67 = 68% of salary (60,000 * 3.75)
- Since 68% > 50%, loan is rejected

---

## 3. Create Loan

### Example 1: Successful Loan Creation
```bash
curl -X POST http://localhost:8000/api/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 1,
    "loan_amount": 500000,
    "interest_rate": 10,
    "tenure": 24
  }'
```

**Response (200 OK):**
```json
{
  "loan_id": 101,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 22117.16
}
```

**What happens:**
- Loan is created in database
- Loan is marked as active and approved
- Monthly EMI is calculated and stored
- Start and end dates are set
- Loan becomes immediately active

---

### Example 2: Loan Rejection
```bash
curl -X POST http://localhost:8000/api/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 5,
    "loan_amount": 1000000,
    "interest_rate": 20,
    "tenure": 12
  }'
```

**Response:**
```json
{
  "loan_id": null,
  "customer_id": 5,
  "loan_approved": false,
  "message": "Credit score <= 10",
  "monthly_installment": 89005.98
}
```

**Explanation:**
- Loan is NOT created
- loan_id is null
- Rejection reason is provided
- EMI is still calculated for reference

---

### Example 3: Auto Interest Rate Correction
```bash
curl -X POST http://localhost:8000/api/create-loan \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 4,
    "loan_amount": 750000,
    "interest_rate": 10,
    "tenure": 36
  }'
```

**Response:**
```json
{
  "loan_id": 102,
  "customer_id": 4,
  "loan_approved": true,
  "message": "Loan approved successfully",
  "monthly_installment": 26717.43
}
```

**Explanation:**
- Requested rate: 10% (below minimum for this score)
- Corrected to: 12%
- EMI recalculated with corrected rate
- Loan created with corrected rate

---

## 4. View Loan Details

### Get Single Loan
```bash
curl http://localhost:8000/api/view-loan/101
```

**Response:**
```json
{
  "loan_id": 101,
  "customer": {
    "customer_id": 1,
    "name": "Rahul Kumar",
    "age": 28,
    "monthly_salary": 75000,
    "approved_limit": 2700000,
    "phone_number": "9876543210"
  },
  "loan_amount": 500000,
  "interest_rate": 10,
  "monthly_installment": 22117.16,
  "tenure": 24,
  "is_approved": true
}
```

---

## 5. View Customer's All Loans

```bash
curl "http://localhost:8000/api/view-loans/?customer_id=1"
```

**Response:**
```json
[
  {
    "loan_id": 101,
    "loan_amount": 500000,
    "interest_rate": 10,
    "monthly_installment": 22117.16,
    "tenure": 24,
    "repayments_left": 24
  },
  {
    "loan_id": 102,
    "loan_amount": 750000,
    "interest_rate": 12,
    "monthly_installment": 26717.43,
    "tenure": 36,
    "repayments_left": 36
  }
]
```

**Explanation:**
- `repayments_left`: Remaining EMIs to be paid
- Multiple active loans shown for the customer

---

## Error Cases

### Example 1: Invalid Age
```bash
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "Minor",
    "last_name": "Age",
    "age": 16,
    "monthly_salary": 50000,
    "phone_number": "1234567890"
  }'
```

**Response (400 Bad Request):**
```json
{
  "success": false,
  "errors": {
    "age": ["Age must be at least 18."]
  }
}
```

---

### Example 2: Missing Required Field
```bash
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{
    "first_name": "John",
    "age": 30,
    "monthly_salary": 50000,
    "phone_number": "1234567890"
  }'
```

**Response (400 Bad Request):**
```json
{
  "success": false,
  "errors": {
    "last_name": ["This field is required."]
  }
}
```

---

### Example 3: Customer Not Found
```bash
curl -X POST http://localhost:8000/api/check-eligibility \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": 9999,
    "loan_amount": 500000,
    "interest_rate": 10,
    "tenure": 12
  }'
```

**Response (404 Not Found):**
```json
{
  "success": false,
  "errors": "Customer with ID 9999 not found"
}
```

---

## Credit Score Ranges & Actions

| Score | Approval | Interest Rate | Action |
|-------|----------|----------------|--------|
| > 50 | ✅ Approve | Any rate OK | Process as requested |
| 30-50 | ✅ Approve | ≥ 12% | Correct if < 12% |
| 10-30 | ✅ Approve | ≥ 16% | Correct if < 16% |
| ≤ 10 | ❌ Reject | N/A | Reject all loans |

---

## EMI Calculation Examples

### Example 1: Simple Loan
```
Principal: 500,000
Annual Rate: 10%
Tenure: 24 months

EMI = 22,117.16 per month
Total Amount = 531,011.84
Total Interest = 31,011.84
```

### Example 2: Large Loan
```
Principal: 2,000,000
Annual Rate: 12%
Tenure: 60 months

EMI = 44,321.91 per month
Total Amount = 2,659,314.60
Total Interest = 659,314.60
```

### Example 3: High Interest Rate
```
Principal: 1,000,000
Annual Rate: 18%
Tenure: 36 months

EMI = 33,469.50 per month
Total Amount = 1,204,902.00
Total Interest = 204,902.00
```

---

## Batch Operations

### Register Multiple Customers
```bash
for i in {1..5}; do
  curl -X POST http://localhost:8000/api/register \
    -H "Content-Type: application/json" \
    -d "{
      \"first_name\": \"Customer$i\",
      \"last_name\": \"Test\",
      \"age\": $((25 + i)),
      \"monthly_salary\": $((50000 + i*10000)),
      \"phone_number\": \"9876543$((210 + i))\"
    }"
done
```