"""
Management command to load sample data for testing.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import random

from core.models import Supplier, SpendRecord, RiskPrediction


class Command(BaseCommand):
    help = 'Load sample suppliers and spend records for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--suppliers',
            type=int,
            default=10,
            help='Number of suppliers to create (default: 10)'
        )
        parser.add_argument(
            '--records',
            type=int,
            default=50,
            help='Number of spend records to create per supplier (default: 50)'
        )

    def handle(self, *args, **options):
        num_suppliers = options['suppliers']
        num_records_per_supplier = options['records']

        self.stdout.write('Creating sample data...')

        # Sample supplier data
        supplier_names = [
            'Acme Corporation', 'Tech Solutions Inc', 'Global Supplies Ltd',
            'Digital Services Co', 'Manufacturing Partners', 'Logistics Experts',
            'Consulting Group', 'Software Systems', 'Hardware Distributors',
            'Service Providers LLC', 'Innovation Labs', 'Enterprise Solutions',
            'Supply Chain Co', 'Business Services', 'Technology Partners'
        ]

        countries = ['USA', 'UK', 'Canada', 'Germany', 'France', 'Japan', 'Australia']
        categories = ['IT Services', 'Manufacturing', 'Logistics', 'Consulting', 'Software', 'Hardware']

        suppliers = []
        for i in range(num_suppliers):
            name = supplier_names[i % len(supplier_names)]
            if i >= len(supplier_names):
                name = f"{name} {i // len(supplier_names) + 1}"
            
            supplier, created = Supplier.objects.get_or_create(
                name=name,
                defaults={
                    'code': f'SUP{i+1:03d}',
                    'country': random.choice(countries),
                    'category': random.choice(categories),
                }
            )
            suppliers.append(supplier)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created supplier: {supplier.name}'))

        # Create spend records
        total_records = 0
        for supplier in suppliers:
            base_amount = random.uniform(1000, 50000)
            for j in range(num_records_per_supplier):
                # Create records over the past 12 months
                days_ago = random.randint(0, 365)
                date = timezone.now().date() - timedelta(days=days_ago)
                
                # Vary amounts with some trend
                variation = random.uniform(0.7, 1.3)
                amount = Decimal(str(round(base_amount * variation, 2)))
                
                SpendRecord.objects.create(
                    supplier=supplier,
                    amount=amount,
                    currency='ZAR',
                    date=date,
                    category=random.choice(['Services', 'Products', 'Licenses', 'Maintenance']),
                    description=f'Sample transaction {j+1} for {supplier.name}',
                )
                total_records += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {len(suppliers)} suppliers and {total_records} spend records.'
            )
        )

