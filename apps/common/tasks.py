import pandas as pd
from celery import shared_task
from apps.customers.models import Customer
from apps.loans.models import Loan

""" here data is only of 300 rows so there is one batch only if it was in 1000s then we can split it into multiple batches """
@shared_task
def ingest_customers():
    df = pd.read_excel("customer_data.xlsx")
    customers = []

    for _, row in df.iterrows():
        customers.append(Customer(
            id=row["customer_id"],
            first_name=row["first_name"],
            last_name=row["last_name"],
            phone_number=row["phone_number"],
            monthly_salary=row["monthly_salary"],
            approved_limit=row["approved_limit"],
            current_debt=row["current_debt"]
        ))

    Customer.objects.bulk_create(customers, ignore_conflicts=True)