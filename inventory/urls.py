"""
inventory/urls.py
-----------------
All URL patterns for the inventory app.
Mounted at /api/ by the root urls.py.
"""

from django.urls import path
from .views import (

    RegisterView,
    LoginView,
    ProfileView,

    StockEntryListCreateView,
    StockEntryDetailView,

    SummaryView,

    DashboardStatsView,
    DashboardTrendsView,

    CategoriesView,
    RegionsView,
)

app_name = 'inventory'

urlpatterns = [

    path('auth/register/', RegisterView.as_view(),   name='auth-register'),
    path('auth/login/',    LoginView.as_view(),      name='auth-login'),
    path('auth/profile/',  ProfileView.as_view(),    name='auth-profile'),


    path('entries/',      StockEntryListCreateView.as_view(), name='entry-list-create'),
    path('entries/<int:pk>/', StockEntryDetailView.as_view(), name='entry-detail'),


    path('summary/',      SummaryView.as_view(),       name='summary'),


    path('dashboard/stats/',  DashboardStatsView.as_view(),  name='dashboard-stats'),
    path('dashboard/trends/', DashboardTrendsView.as_view(), name='dashboard-trends'),


    path('categories/', CategoriesView.as_view(), name='categories'),
    path('regions/',    RegionsView.as_view(),    name='regions'),
]
