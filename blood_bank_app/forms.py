# core/forms.py
from django import forms
from .models import Donor, BloodUnit, BloodRequest
from django.forms import ModelForm

class DonorRegistrationForm(forms.ModelForm):
    class Meta:
        model = Donor
        fields = ['name', 'blood_group', 'age', 'phone_number', 'last_donation_date']
        widgets = {
            # Use a standard date picker for better UX
            'last_donation_date': forms.DateInput(attrs={'type': 'date'}),
        }

class BloodUnitForm(forms.ModelForm):
    # Ensure only eligible donors are easily selectable
    donor = forms.ModelChoiceField(
        queryset=Donor.objects.filter(is_eligible=True).order_by('name'),
        required=True,
        label="Associated Donor"
    )

    class Meta:
        model = BloodUnit
        fields = ['unit_id', 'blood_group', 'collection_date', 'expiry_date', 'donor']
        widgets = {
            'collection_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
        }

class BloodRequestForm(ModelForm):
    class Meta:
        model = BloodRequest
        fields = [
            'recipient_name', 'request_group', 'quantity_units', 
            'urgency', 'hospital_name', 'contact_person', 
            'contact_phone'
        ]
        labels = {
            'request_group': 'Required Blood Group',
            'quantity_units': 'Quantity (Units Needed)',
        }