from django.db import models
from django.core.validators import MinValueValidator
from apps.customers.models import Customer


class Loan(models.Model):
    loan_id = models.AutoField(primary_key=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='loans')
    loan_amount = models.FloatField(validators=[MinValueValidator(0)])
    interest_rate = models.FloatField(validators=[MinValueValidator(0)])
    tenure = models.IntegerField(validators=[MinValueValidator(1)])  # months
    monthly_installment = models.FloatField(validators=[MinValueValidator(0)])
    emis_paid_on_time = models.IntegerField(default=0)
    emis_paid = models.IntegerField(default=0)  # Total EMIs paid
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'loans'
        ordering = ['-created_at']

    def __str__(self):
        return f"Loan {self.loan_id} for {self.customer}"