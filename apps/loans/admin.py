from django.contrib import admin
from apps.loans.models import Loan


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ['loan_id', 'customer', 'loan_amount', 'interest_rate', 'tenure', 'is_approved', 'is_active']
    list_filter = ['created_at', 'is_approved', 'is_active']
    search_fields = ['customer__first_name', 'customer__last_name', 'loan_id']
    readonly_fields = ['loan_id', 'created_at', 'updated_at']
