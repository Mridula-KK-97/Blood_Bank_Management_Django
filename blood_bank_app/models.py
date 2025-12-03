# core/models.py
from django.db import models
from django.utils import timezone

# Choices for blood groups
BLOOD_GROUPS = (
    ('A+', 'A Positive'), ('A-', 'A Negative'),
    ('B+', 'B Positive'), ('B-', 'B Negative'),
    ('AB+', 'AB Positive'), ('AB-', 'AB Negative'),
    ('O+', 'O Positive'), ('O-', 'O Negative'),
)

class Donor(models.Model):
    """Stores information about a blood donor."""
    name = models.CharField(max_length=100)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    age = models.IntegerField()
    phone_number = models.CharField(max_length=15, unique=True)
    last_donation_date = models.DateField(default=timezone.now)
    is_eligible = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.blood_group})"

    def calculate_eligibility(self):
        """Checks if 90 days have passed since the last donation."""
        return (timezone.now().date() - self.last_donation_date).days >= 90

class BloodUnit(models.Model):
    """Stores information about a collected unit of blood."""
    unit_id = models.CharField(max_length=20, unique=True, primary_key=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    collection_date = models.DateField(default=timezone.now)
    expiry_date = models.DateField()
    status = models.CharField(max_length=10, choices=[('Available', 'Available'), ('Issued', 'Issued'), ('Expired', 'Expired')], default='Available')
    donor = models.ForeignKey(Donor, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Unit {self.unit_id} ({self.blood_group})"

    @property
    def is_expired(self):
        return self.expiry_date < timezone.now().date()


# Choices for request status
REQUEST_STATUSES = (
    ('Pending', 'Pending Review'),
    ('Approved', 'Approved - Stock Reserved'),
    ('Rejected', 'Rejected - No Stock'),
    ('Fulfilled', 'Fulfilled - Issued to Recipient'),
)

class BloodRequest(models.Model):
    """Stores information about a formal request for blood."""
    
    # Request Details
    request_group = models.CharField(max_length=3, choices=BLOOD_GROUPS) # BLOOD_GROUPS imported earlier
    quantity_units = models.IntegerField(verbose_name="Quantity (Units)")
    request_date = models.DateTimeField(default=timezone.now)
    urgency = models.CharField(
        max_length=10, 
        choices=[('Normal', 'Normal'), ('Urgent', 'Urgent')],
        default='Normal'
    )

    # Recipient/Hospital Details
    hospital_name = models.CharField(max_length=100)
    recipient_name = models.CharField(max_length=100, blank=True, null=True)
    contact_person = models.CharField(max_length=100)
    contact_phone = models.CharField(max_length=15)
    
    # Management Details
    status = models.CharField(max_length=10, choices=REQUEST_STATUSES, default='Pending')
    
    def __str__(self):
        return f"Request for {self.quantity_units} of {self.request_group} ({self.status})"