from datetime import datetime
from django.db.models import Sum
from apps.loans.models import Loan
from apps.customers.models import Customer


class CreditScoreService:
    """
    Service to calculate credit score based on historical loan data.
    Credit score is out of 100.
    """

    MAX_SCORE = 100

    @staticmethod
    def calculate_credit_score(customer_id):
        """
        Calculate credit score for a customer based on:
        1. Past loans paid on time
        2. Number of loans taken in past
        3. Loan activity in current year
        4. Loan approved volume
        """
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return 0

        # Check if sum of current loans > approved limit
        current_loans_sum = Loan.objects.filter(
            customer=customer, is_active=True, is_approved=True
        ).aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0

        if current_loans_sum > customer.approved_limit:
            return 0

        # Get all loans for the customer
        all_loans = Loan.objects.filter(customer=customer)

        if not all_loans.exists():
            # New customer with no loan history
            return 50  # Default score for new customers

        score = 0

        # 1. Past loans paid on time (max 30 points)
        total_loans = all_loans.count()
        if total_loans > 0:
            paid_on_time_loans = all_loans.filter(is_active=False).count()
            on_time_ratio = paid_on_time_loans / total_loans
            score += min(30, on_time_ratio * 30)

        # 2. Number of loans taken (max 20 points) - more loans = more creditworthy
        score += min(20, total_loans * 2)

        # 3. Loan activity in current year (max 25 points)
        current_year = datetime.now().year
        current_year_loans = all_loans.filter(start_date__year=current_year).count()
        score += min(25, current_year_loans * 5)

        # 4. Loan approved volume (max 25 points)
        total_approved_volume = (
            all_loans.filter(is_approved=True).aggregate(
                Sum('loan_amount')
            )['loan_amount__sum']
            or 0
        )
        # Normalize by approved limit
        if customer.approved_limit > 0:
            volume_ratio = total_approved_volume / customer.approved_limit
            score += min(25, volume_ratio * 25)

        return min(CreditScoreService.MAX_SCORE, score)

    @staticmethod
    def get_approval_status(credit_score, interest_rate, monthly_salary, monthly_emi_sum):
        """
        Determine approval status based on credit score and other conditions.

        Returns:
            - approved: bool
            - corrected_interest_rate: float (same as interest_rate if valid)
        """
        # Check if EMI sum exceeds 50% of monthly salary
        if monthly_emi_sum > 0.5 * monthly_salary:
            return {
                "approved": False,
                "corrected_interest_rate": interest_rate,
                "reason": "EMI exceeds 50% of monthly salary",
            }

        # Determine approval based on credit score
        if credit_score > 50:
            return {
                "approved": True,
                "corrected_interest_rate": interest_rate,
                "reason": "Credit score > 50",
            }
        elif 30 < credit_score <= 50:
            if interest_rate >= 12:
                return {
                    "approved": True,
                    "corrected_interest_rate": interest_rate,
                    "reason": "Credit score in range (30, 50] with valid interest rate",
                }
            else:
                return {
                    "approved": True,
                    "corrected_interest_rate": 12,
                    "reason": "Credit score in range (30, 50] - interest rate corrected to 12%",
                }
        elif 10 < credit_score <= 30:
            if interest_rate >= 16:
                return {
                    "approved": True,
                    "corrected_interest_rate": interest_rate,
                    "reason": "Credit score in range (10, 30] with valid interest rate",
                }
            else:
                return {
                    "approved": True,
                    "corrected_interest_rate": 16,
                    "reason": "Credit score in range (10, 30] - interest rate corrected to 16%",
                }
        else:  # credit_score <= 10
            return {
                "approved": False,
                "corrected_interest_rate": interest_rate,
                "reason": "Credit score <= 10",
            }

    @staticmethod
    def calculate_monthly_emi(principal, annual_rate, tenure_months):
        """
        Calculate monthly EMI using compound interest formula.
        EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)
        where:
            P = Principal loan amount
            r = Monthly interest rate (annual_rate / 12 / 100)
            n = Number of months (tenure)
        """
        if tenure_months <= 0:
            return 0

        monthly_rate = annual_rate / 12 / 100

        if monthly_rate == 0:
            return principal / tenure_months

        numerator = principal * monthly_rate * ((1 + monthly_rate) ** tenure_months)
        denominator = ((1 + monthly_rate) ** tenure_months) - 1

        emi = numerator / denominator
        return round(emi, 2)
