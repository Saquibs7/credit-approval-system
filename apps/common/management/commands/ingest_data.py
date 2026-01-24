from django.core.management.base import BaseCommand
from apps.common.tasks import ingest_customers, ingest_loans


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--async',
            action='store_true',
            dest='async',
            help='Run ingestion tasks asynchronously using Celery',
        )

    def handle(self, *args, **options):
        if options.get('async'):
            self.stdout.write("Starting async data ingestion...")
            # Schedule Celery tasks
            ingest_customers.delay()
            ingest_loans.delay()
            self.stdout.write(self.style.SUCCESS("Async tasks scheduled successfully!"))
        else:
            self.stdout.write("Starting synchronous data ingestion...")
            result1 = ingest_customers()
            self.stdout.write(self.style.SUCCESS(result1))
            
            result2 = ingest_loans()
            self.stdout.write(self.style.SUCCESS(result2))
