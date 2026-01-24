import pandas as pd
from celery import shared_task
from datetime import datetime
from apps.customers.models import Customer
from apps.loans.models import Loan

""" 
Background tasks for data ingestion from Excel files.
Data is split into batches for efficient processing.
"""


@shared_task
def ingest_customers():
    """
    Ingest customer data from customer_data.xlsx.
    This task reads the Excel file and creates customer records in the database.
    """
    try:
        df = pd.read_excel("apps/common/customer_data.xlsx")
        customers = []

        for _, row in df.iterrows():
            customers.append(Customer(
                customer_id=int(row["customer_id"]),
                first_name=str(row["first_name"]),
                last_name=str(row["last_name"]),
                phone_number=str(row["phone_number"]),
                monthly_salary=float(row["monthly_salary"]),
                approved_limit=float(row["approved_limit"]),
                current_debt=float(row["current_debt"]),
                age=int(row.get("age", 30))  # Default age if not provided
            ))

        # Bulk create with ignore_conflicts to skip existing customers
        Customer.objects.bulk_create(customers, ignore_conflicts=True)
        return f"Successfully ingested {len(customers)} customers"
    except Exception as e:
        return f"Error ingesting customers: {str(e)}"


@shared_task
def ingest_loans():
    """
    Ingest loan data from loan_data.xlsx.
    This task reads the Excel file and creates loan records in the database.
    """
    try:
        df = pd.read_excel("apps/common/loan_data.xlsx")
        loans = []

        for _, row in df.iterrows():
            customer_id = int(row["customer_id"])
            try:
                customer = Customer.objects.get(customer_id=customer_id)
                
                start_date = pd.to_datetime(row["start_date"]).date()
                end_date = pd.to_datetime(row["end_date"]).date()
                
                loan = Loan(
                    customer=customer,
                    loan_amount=float(row["loan_amount"]),
                    interest_rate=float(row["interest_rate"]),
                    tenure=int(row["tenure"]),
                    monthly_installment=float(row.get("monthly_repayment", 0)),
                    emis_paid_on_time=int(row.get("EMIs_paid_on_time", 0)),
                    start_date=start_date,
                    end_date=end_date,
                    is_active=(end_date > datetime.now().date()),
                    is_approved=True
                )
                loans.append(loan)
            except Customer.DoesNotExist:
                # Skip loans for non-existent customers
                continue

        # Bulk create loans
        Loan.objects.bulk_create(loans, ignore_conflicts=True)
        return f"Successfully ingested {len(loans)} loans"
    except Exception as e:
        return f"Error ingesting loans: {str(e)}"