# core/urls.py
from django.urls import path
from . import views


urlpatterns = [
    path('', views.home_view, name='home'),
    path('register/', views.donor_register, name='donor_register'),
    path('list/', views.donor_list, name='donor_list'),
    path('stock/', views.inventory_stock, name='inventory_stock'), # New path for stock
    path('unit/create/', views.unit_create, name='unit_create'), # Mapped to unit_create view
    # Note the path captures the unit_id string: <str:unit_id>
    path('unit/issue/<str:unit_id>/', views.unit_issue, name='unit_issue'), # Mapped to unit_issue view

    path('request/submit/', views.request_submit, name='request_submit'),
    path('request/list/', views.request_list, name='request_list'), # Staff view
    # Path for staff to change status: request/manage/123/Approved
    path('request/manage/<int:request_id>/<str:new_status>/', views.request_manage, name='request_manage'),
    path('report/stock/', views.reporting_stock_summary, name='report_stock_summary'),
    path('report/donations/', views.reporting_donation_stats, name='report_donation_stats'),
]