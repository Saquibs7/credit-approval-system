from django.db import models
class Customer(models.Model):
    first_name=models.CharField(max_length=30)
    last_name=models.CharField(max_length=30)
    age=models.IntegerField()
    phone_number=models.CharField(max_length=15,unique=True)
    monthly_salary=models.FloatField()
    approved_limit=models.FloatField()
    current_debt=models.FloatField(default=0.0)
    created_at=models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

