# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from .forms import DonorRegistrationForm, BloodUnitForm
from .models import Donor,BloodUnit,BLOOD_GROUPS
from django.db.models import Sum, F, Q, Count #
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from .forms import BloodRequestForm # Import the new form
from .models import BloodRequest,REQUEST_STATUSES # Import the new model
from django.db.models.functions import TruncMonth

def home_view(request):
    """Renders the home page of the blood bank application."""
    # Note: Django looks for templates in core/templates/core/home.html by default
    return render(request, 'blood_bank_app/home.html')

@login_required
def donor_register(request):
    if request.method == 'POST':
        form = DonorRegistrationForm(request.POST)
        if form.is_valid():
            # Save the new donor
            new_donor = form.save(commit=False)
            
            # Recalculate eligibility based on the input date
            new_donor.is_eligible = new_donor.calculate_eligibility()
            new_donor.save()
            
            # Redirect to a confirmation page or home
            return redirect('donor_list')  
    else:
        form = DonorRegistrationForm()
        
    context = {'form': form}
    return render(request, 'blood_bank_app/donor_register.html', context)

@login_required
def donor_list(request):
    donors = Donor.objects.all().order_by('name')
    context = {'donors': donors}
    return render(request, 'blood_bank_app/donor_list.html', context)

@login_required
def inventory_stock(request):
    # 1. Calculate the count of AVAILABLE units for each blood group
    stock_summary = BloodUnit.objects.filter(
        status='Available'
    ).values('blood_group').annotate(
        # Corrected: Use Count('blood_group') to count the units in each group
        count=Count('blood_group')
    ).order_by('blood_group')

    # Re-map the choices to display full names (used in template)
    group_map = dict(BLOOD_GROUPS)
    
    # 2. Get detailed list of all AVAILABLE units
    available_units = BloodUnit.objects.filter(status='Available').order_by('expiry_date')
    
    # Check for expiration right before rendering and update database status
    for unit in available_units:
        if unit.is_expired:
            unit.status = 'Expired'
            unit.save() 
            
    # Re-run the filter to get only truly AVAILABLE units after update
    available_units = BloodUnit.objects.filter(status='Available').order_by('expiry_date')

    context = {
        'stock_summary': stock_summary,
        'group_map': group_map,
        'available_units': available_units,
    }
    return render(request, 'blood_bank_app/inventory_stock.html', context)

@login_required # Uncomment this when user authentication is set up
def unit_create(request):
    if request.method == 'POST':
        form = BloodUnitForm(request.POST)
        if form.is_valid():
            new_unit = form.save(commit=False)
            
            # Auto-calculate expiry date (e.g., 42 days for red blood cells) 
            # This can be refined later based on component type
            if not new_unit.expiry_date:
                 new_unit.expiry_date = new_unit.collection_date + timedelta(days=42)
            
            new_unit.save()
            
            # Optional: Update the donor's last donation date to today
            donor = new_unit.donor
            donor.last_donation_date = new_unit.collection_date
            donor.is_eligible = False # Donor is now temporarily ineligible
            donor.save()
            
            return redirect('inventory_stock')
    else:
        form = BloodUnitForm(initial={
            'collection_date': timezone.now().date(),
            # Optionally pre-fill expiry based on today's date + 42 days
            'expiry_date': timezone.now().date() + timedelta(days=42)
        })
        
    context = {'form': form}
    return render(request, 'blood_bank_app/unit_create.html', context)


# --- NEW VIEW: Issue a Blood Unit (Mark as Issued) ---
@login_required 
def unit_issue(request, unit_id):
    # Retrieve the unit or return a 404 error if not found
    unit = get_object_or_404(BloodUnit, unit_id=unit_id)
    
    if request.method == 'POST':
        # Simple confirmation, no form needed for this action
        if unit.status == 'Available' and not unit.is_expired:
            unit.status = 'Issued'
            # In a real app, you'd log recipient details here.
            unit.save()
            return redirect('inventory_stock')
        else:
            # Handle cases where unit is already issued or expired
            return render(request, 'blood_bank_app/unit_issue_error.html', {'unit': unit})

    context = {'unit': unit}
    return render(request, 'blood_bank_app/unit_issue_confirm.html', context)

# --- NEW VIEW: Public Request Submission ---
def request_submit(request):
    if request.method == 'POST':
        form = BloodRequestForm(request.POST)
        if form.is_valid():
            form.save()
            return render(request, 'blood_bank_app/request_success.html')
    else:
        form = BloodRequestForm()
        
    context = {'form': form}
    return render(request, 'blood_bank_app/request_submit.html', context)


# --- NEW VIEW: Staff View of All Requests ---
@login_required
def request_list(request):
    # Order by date, with Urgent requests appearing first
    requests = BloodRequest.objects.all().order_by(F('urgency').desc(), 'request_date')
    
    # We also need the current stock levels to help staff make decisions
    stock_summary = BloodUnit.objects.filter(status='Available').values('blood_group').annotate(count=Count('blood_group'))
    stock_map = {item['blood_group']: item['count'] for item in stock_summary}

    context = {
        'requests': requests,
        'stock_map': stock_map,
        'group_choices': dict(BLOOD_GROUPS)
    }
    return render(request, 'blood_bank_app/request_list.html', context)


# --- NEW VIEW: Staff Action to Manage/Change Status ---
@login_required
def request_manage(request, request_id, new_status):
    req = get_object_or_404(BloodRequest, id=request_id)
    
    # Simple validation to ensure the status is valid
    valid_statuses = [s[0] for s in REQUEST_STATUSES]
    if new_status in valid_statuses:
        req.status = new_status
        req.save()
        
        # Optional: Add logic here to automatically issue units if status is 'Fulfilled' 
        # or handle rejection notifications.
        
    return redirect('request_list')

# --- NEW VIEW: Stock Summary Report ---
@login_required
def reporting_stock_summary(request):
    today = timezone.now().date()
    
    # 1. Total Stock Available by Group
    total_stock = BloodUnit.objects.filter(
        status='Available'
    ).values('blood_group').annotate(
        count=Count('blood_group')
    ).order_by('blood_group')
    
    # 2. Units Expiring Soon (e.g., within the next 30 days)
    expiring_soon = BloodUnit.objects.filter(
        status='Available',
        expiry_date__gte=today,
        expiry_date__lte=today + timedelta(days=30)
    ).order_by('expiry_date')

    # 3. Units Expired (already set to 'Expired' but good for historical tracking)
    expired_units_count = BloodUnit.objects.filter(status='Expired').count()

    context = {
        'total_stock': total_stock,
        'expiring_soon': expiring_soon,
        'expired_count': expired_units_count,
        'group_choices': dict(BLOOD_GROUPS),
        'days_warning': 30
    }
    return render(request, 'blood_bank_app/reporting_stock_summary.html', context)


# --- NEW VIEW: Donation Statistics Report ---
@login_required
def reporting_donation_stats(request):
    # 1. Donations Grouped by Month
    monthly_donations = BloodUnit.objects.filter(
        status__in=['Available', 'Issued', 'Fulfilled'] # Count successful blood acquisitions
    ).annotate(
        month=TruncMonth('collection_date') # Group by the month of collection
    ).values('month').annotate(
        # FIX REQUIRED HERE: Change 'id' to 'unit_id'
        total_donations=Count('unit_id') 
    ).order_by('month')
    
    # Format the dates for better template display
    for stat in monthly_donations:
        stat['month_display'] = stat['month'].strftime('%B %Y')

    # 2. Total Registered Donors
    total_donors = Donor.objects.count()
    
    # 3. Donation Distribution by Blood Group (This section was already correct)
    group_distribution = BloodUnit.objects.filter(
        status__in=['Available', 'Issued', 'Fulfilled']
    ).values('blood_group').annotate(
        count=Count('unit_id')
    ).order_by('-count')

    context = {
        'monthly_donations': monthly_donations,
        'total_donors': total_donors,
        'group_distribution': group_distribution,
        'group_choices': dict(BLOOD_GROUPS)
    }
    return render(request, 'blood_bank_app/reporting_donation_stats.html', context)