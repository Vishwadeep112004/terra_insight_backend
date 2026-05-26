"""
portpulse_backend/urls.py
--------------------------
Root URL configuration. All API routes are namespaced under /api/.
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [

    path('admin/', admin.site.urls),


    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),


    path('api/', include('inventory.urls')),
]
