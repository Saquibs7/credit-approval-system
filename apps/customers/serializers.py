from rest_framework import serializers
from apps.customers.models import Customer


class CustomerRegisterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'age', 'monthly_salary', 'phone_number']

    def validate_age(self, value):
        if value < 18:
            raise serializers.ValidationError("Age must be at least 18.")
        return value

    def validate_monthly_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Monthly salary must be greater than 0.")
        return value

    def create(self, validated_data):
        # Calculate approved limit: 36 * monthly_salary, rounded to nearest lakh
        monthly_salary = validated_data['monthly_salary']
        approved_limit = round((36 * monthly_salary) / 100000) * 100000  # Round to nearest lakh
        
        customer = Customer.objects.create(
            **validated_data,
            approved_limit=approved_limit
        )
        return customer


class CustomerResponseSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = ['customer_id', 'name', 'age', 'monthly_salary', 'approved_limit', 'phone_number']
        read_only_fields = ['customer_id', 'approved_limit']

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"
