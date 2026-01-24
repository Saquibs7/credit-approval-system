"""
Test cases for the Credit Approval System API.
Run these tests using: python backend/manage.py test
"""

from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from apps.customers.models import Customer
from apps.loans.models import Loan
from apps.loans.services import CreditScoreService


class CustomerRegistrationTest(TestCase):
    """Test customer registration endpoint"""
    
    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/register'
    
    def test_valid_customer_registration(self):
        """Test successful customer registration"""
        data = {
            "first_name": "John",
            "last_name": "Doe",
            "age": 30,
            "monthly_salary": 50000,
            "phone_number": "9876543210"
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], "John Doe")
        self.assertEqual(response.data['approved_limit'], 1800000)
    
    def test_invalid_age(self):
        """Test registration with age < 18"""
        data = {
            "first_name": "Jane",
            "last_name": "Doe",
            "age": 16,
            "monthly_salary": 50000,
            "phone_number": "9876543211"
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_invalid_salary(self):
        """Test registration with invalid salary"""
        data = {
            "first_name": "Jane",
            "last_name": "Doe",
            "age": 25,
            "monthly_salary": -1000,
            "phone_number": "9876543211"
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_duplicate_phone_number(self):
        """Test registration with duplicate phone number"""
        Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="9876543210",
            monthly_salary=50000,
            approved_limit=1800000
        )
        
        data = {
            "first_name": "Jane",
            "last_name": "Doe",
            "age": 25,
            "monthly_salary": 40000,
            "phone_number": "9876543210"
        }
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoanEligibilityTest(TestCase):
    """Test loan eligibility checking"""
    
    def setUp(self):
        self.client = APIClient()
        self.eligibility_url = '/api/check-eligibility'
        
        # Create test customer
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="9876543210",
            monthly_salary=50000,
            approved_limit=1800000
        )
    
    def test_high_credit_score_approval(self):
        """Test approval with high credit score (>50)"""
        data = {
            "customer_id": self.customer.customer_id,
            "loan_amount": 500000,
            "interest_rate": 10,
            "tenure": 12
        }
        response = self.client.post(self.eligibility_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['approval'])
    
    def test_low_interest_rate_correction(self):
        """Test interest rate correction for mid-range credit score"""
        # Create some loan history for the customer
        start_date = datetime.now().date()
        end_date = start_date + relativedelta(months=12)
        
        Loan.objects.create(
            customer=self.customer,
            loan_amount=100000,
            interest_rate=12,
            tenure=12,
            monthly_installment=8863,
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            is_active=False
        )
        
        data = {
            "customer_id": self.customer.customer_id,
            "loan_amount": 200000,
            "interest_rate": 8,
            "tenure": 12
        }
        response = self.client.post(self.eligibility_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Interest rate should be corrected to minimum slab
        self.assertGreaterEqual(response.data['corrected_interest_rate'], 8)
    
    def test_emi_exceeding_salary_limit(self):
        """Test rejection when EMI exceeds 50% of salary"""
        # Create loan with high monthly payment
        start_date = datetime.now().date()
        end_date = start_date + relativedelta(months=12)
        
        Loan.objects.create(
            customer=self.customer,
            loan_amount=2000000,
            interest_rate=15,
            tenure=12,
            monthly_installment=30000,  # 60% of 50000 salary
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            is_active=True
        )
        
        data = {
            "customer_id": self.customer.customer_id,
            "loan_amount=100000,
            "interest_rate": 10,
            "tenure": 12
        }
        response = self.client.post(self.eligibility_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['approval'])


class LoanCreationTest(TestCase):
    """Test loan creation"""
    
    def setUp(self):
        self.client = APIClient()
        self.create_loan_url = '/api/create-loan'
        
        # Create test customer
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="9876543210",
            monthly_salary=50000,
            approved_limit=1800000
        )
    
    def test_successful_loan_creation(self):
        """Test successful loan creation"""
        data = {
            "customer_id": self.customer.customer_id,
            "loan_amount": 500000,
            "interest_rate": 10,
            "tenure": 12
        }
        response = self.client.post(self.create_loan_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['loan_approved'])
        self.assertIsNotNone(response.data['loan_id'])
        self.assertEqual(response.data['customer_id'], self.customer.customer_id)
    
    def test_loan_creation_invalid_customer(self):
        """Test loan creation for non-existent customer"""
        data = {
            "customer_id": 9999,
            "loan_amount": 500000,
            "interest_rate": 10,
            "tenure": 12
        }
        response = self.client.post(self.create_loan_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CreditScoreCalculationTest(TestCase):
    """Test credit score calculation logic"""
    
    def setUp(self):
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="9876543210",
            monthly_salary=50000,
            approved_limit=1800000
        )
    
    def test_no_loan_history(self):
        """Test credit score for customer with no loan history"""
        score = CreditScoreService.calculate_credit_score(self.customer.customer_id)
        self.assertEqual(score, 50)  # Default score for new customers
    
    def test_current_debt_exceeds_limit(self):
        """Test credit score when current debt exceeds approved limit"""
        start_date = datetime.now().date()
        end_date = start_date + relativedelta(months=12)
        
        Loan.objects.create(
            customer=self.customer,
            loan_amount=2000000,  # Exceeds approved limit
            interest_rate=10,
            tenure=12,
            monthly_installment=8863,
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            is_active=True
        )
        
        score = CreditScoreService.calculate_credit_score(self.customer.customer_id)
        self.assertEqual(score, 0)  # Score is 0 when debt exceeds limit
    
    def test_emi_calculation(self):
        """Test monthly EMI calculation"""
        principal = 500000
        annual_rate = 10
        tenure_months = 12
        
        emi = CreditScoreService.calculate_monthly_emi(principal, annual_rate, tenure_months)
        self.assertGreater(emi, 0)
        # EMI should be approximately 43084 (using compound interest formula)
        self.assertAlmostEqual(emi, 43084.50, delta=100)


class LoanViewTest(TestCase):
    """Test loan viewing endpoints"""
    
    def setUp(self):
        self.client = APIClient()
        
        # Create test customer
        self.customer = Customer.objects.create(
            first_name="John",
            last_name="Doe",
            age=30,
            phone_number="9876543210",
            monthly_salary=50000,
            approved_limit=1800000
        )
        
        # Create test loans
        start_date = datetime.now().date()
        end_date = start_date + relativedelta(months=12)
        
        self.loan1 = Loan.objects.create(
            customer=self.customer,
            loan_amount=500000,
            interest_rate=10,
            tenure=12,
            monthly_installment=43084,
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            is_active=True
        )
        
        self.loan2 = Loan.objects.create(
            customer=self.customer,
            loan_amount=300000,
            interest_rate=12,
            tenure=12,
            monthly_installment=26717,
            start_date=start_date,
            end_date=end_date,
            is_approved=True,
            is_active=True
        )
    
    def test_view_single_loan(self):
        """Test viewing a single loan"""
        response = self.client.get(f'/api/view-loan/{self.loan1.loan_id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['loan_id'], self.loan1.loan_id)
        self.assertEqual(response.data['loan_amount'], 500000)
    
    def test_view_customer_loans(self):
        """Test viewing all loans for a customer"""
        response = self.client.get(
            f'/api/view-loans/?customer_id={self.customer.customer_id}'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
    
    def test_view_nonexistent_loan(self):
        """Test viewing non-existent loan"""
        response = self.client.get('/api/view-loan/9999')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
