from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, ValidationError
from django.db.models import Sum
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

from apps.loans.models import Loan
from apps.customers.models import Customer
from apps.loans.serializers import (
    LoanSerializer,
    CheckEligibilitySerializer,
    CheckEligibilityResponseSerializer,
    CreateLoanSerializer,
    CreateLoanResponseSerializer,
    ViewLoanSerializer,
    ViewLoansListSerializer,
)
from apps.loans.services import CreditScoreService


class LoanViewSet(viewsets.ModelViewSet):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer
    lookup_field = 'loan_id'

    @action(detail=False, methods=['post'])
    def check_eligibility(self, request):
        """
        Check loan eligibility based on credit score.
        
        Request body:
        {
            "customer_id": 1,
            "loan_amount": 100000,
            "interest_rate": 10,
            "tenure": 12
        }
        """
        serializer = CheckEligibilitySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        interest_rate = serializer.validated_data['interest_rate']
        tenure = serializer.validated_data['tenure']

        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "errors": f"Customer with ID {customer_id} not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Calculate credit score
        credit_score = CreditScoreService.calculate_credit_score(customer_id)

        # Calculate monthly EMI
        monthly_emi = CreditScoreService.calculate_monthly_emi(
            loan_amount, interest_rate, tenure
        )

        # Calculate sum of current EMIs
        current_loans = Loan.objects.filter(
            customer=customer, is_active=True, is_approved=True
        )
        monthly_emi_sum = (
            current_loans.aggregate(Sum('monthly_installment'))['monthly_installment__sum'] or 0
        ) + monthly_emi

        # Check approval status
        approval_info = CreditScoreService.get_approval_status(
            credit_score, interest_rate, customer.monthly_salary, monthly_emi_sum
        )

        response_data = {
            "customer_id": customer_id,
            "approval": approval_info["approved"],
            "interest_rate": interest_rate,
            "corrected_interest_rate": approval_info["corrected_interest_rate"],
            "tenure": tenure,
            "monthly_installment": monthly_emi,
        }

        response_serializer = CheckEligibilityResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def create_loan(self, request):
        """
        Create a new loan after checking eligibility.
        
        Request body:
        {
            "customer_id": 1,
            "loan_amount": 100000,
            "interest_rate": 10,
            "tenure": 12
        }
        """
        serializer = CreateLoanSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    "success": False,
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        customer_id = serializer.validated_data['customer_id']
        loan_amount = serializer.validated_data['loan_amount']
        interest_rate = serializer.validated_data['interest_rate']
        tenure = serializer.validated_data['tenure']

        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "errors": f"Customer with ID {customer_id} not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Calculate credit score
        credit_score = CreditScoreService.calculate_credit_score(customer_id)

        # Calculate monthly EMI
        monthly_emi = CreditScoreService.calculate_monthly_emi(
            loan_amount, interest_rate, tenure
        )

        # Calculate sum of current EMIs
        current_loans = Loan.objects.filter(
            customer=customer, is_active=True, is_approved=True
        )
        monthly_emi_sum = (
            current_loans.aggregate(Sum('monthly_installment'))['monthly_installment__sum'] or 0
        ) + monthly_emi

        # Check approval status
        approval_info = CreditScoreService.get_approval_status(
            credit_score, interest_rate, customer.monthly_salary, monthly_emi_sum
        )

        if approval_info["approved"]:
            # Use corrected interest rate
            corrected_rate = approval_info["corrected_interest_rate"]
            # Recalculate EMI with corrected rate
            monthly_emi = CreditScoreService.calculate_monthly_emi(
                loan_amount, corrected_rate, tenure
            )

            # Create loan
            start_date = datetime.now().date()
            end_date = start_date + relativedelta(months=tenure)

            loan = Loan.objects.create(
                customer=customer,
                loan_amount=loan_amount,
                interest_rate=corrected_rate,
                tenure=tenure,
                monthly_installment=monthly_emi,
                start_date=start_date,
                end_date=end_date,
                is_approved=True,
                is_active=True,
            )

            response_data = {
                "loan_id": loan.loan_id,
                "customer_id": customer_id,
                "loan_approved": True,
                "message": "Loan approved successfully",
                "monthly_installment": monthly_emi,
            }
        else:
            response_data = {
                "loan_id": None,
                "customer_id": customer_id,
                "loan_approved": False,
                "message": approval_info["reason"],
                "monthly_installment": monthly_emi,
            }

        response_serializer = CreateLoanResponseSerializer(response_data)
        return Response(response_serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def view_loan(self, request, loan_id=None):
        """
        View details of a specific loan.
        """
        try:
            loan = Loan.objects.get(loan_id=loan_id)
        except Loan.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "errors": f"Loan with ID {loan_id} not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ViewLoanSerializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def view_loans(self, request):
        """
        View all loans for a specific customer.
        
        Query parameter: customer_id
        """
        customer_id = request.query_params.get('customer_id')
        if not customer_id:
            return Response(
                {
                    "success": False,
                    "errors": "customer_id query parameter is required"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response(
                {
                    "success": False,
                    "errors": f"Customer with ID {customer_id} not found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        loans = Loan.objects.filter(customer=customer, is_approved=True)
        serializer = ViewLoansListSerializer(loans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
