from rest_framework import status, viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta

from apps.customers.models import Customer
from apps.customers.serializers import CustomerRegisterSerializer, CustomerResponseSerializer


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerResponseSerializer

    @action(detail=False, methods=['post'])
    def register(self, request):
        """
        Register a new customer.
        
        Request body:
        {
            "first_name": "John",
            "last_name": "Doe",
            "age": 30,
            "monthly_salary": 50000,
            "phone_number": "1234567890"
        }
        """
        serializer = CustomerRegisterSerializer(data=request.data)
        if serializer.is_valid():
            customer = serializer.save()
            response_serializer = CustomerResponseSerializer(customer)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        return Response(
            {
                "success": False,
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )
