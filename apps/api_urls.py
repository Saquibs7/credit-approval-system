from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.customers.views import CustomerViewSet
from apps.loans.views import LoanViewSet

router = DefaultRouter()
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'loans', LoanViewSet, basename='loan')

urlpatterns = [
    path('', include(router.urls)),
    path('register', CustomerViewSet.as_view({'post': 'register'}), name='register'),
    path('check-eligibility', LoanViewSet.as_view({'post': 'check_eligibility'}), name='check-eligibility'),
    path('create-loan', LoanViewSet.as_view({'post': 'create_loan'}), name='create-loan'),
    path('view-loan/<int:loan_id>', LoanViewSet.as_view({'get': 'view_loan'}), name='view-loan'),
    path('view-loans/', LoanViewSet.as_view({'get': 'view_loans'}), name='view-loans'),
]
