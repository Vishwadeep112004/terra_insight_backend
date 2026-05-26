"""
inventory/views.py
------------------
All API views for the PortPulse Inventory Dashboard.

Endpoints:
  Auth:
    POST   /api/auth/register/
    POST   /api/auth/login/
    GET    /api/auth/profile/

  Entries:
    GET    /api/entries/        — list with filter/search/sort
    POST   /api/entries/        — create
    DELETE /api/entries/<id>/   — delete

  Summary:
    GET    /api/summary/

  Dashboard:
    GET    /api/dashboard/stats/
    GET    /api/dashboard/trends/

  Metadata:
    GET    /api/categories/
    GET    /api/regions/
"""

from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db.models import Sum, Count, Q

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken

from .models import StockEntry, Category, Region, Status
from .serializers import (
    RegisterSerializer,
    UserProfileSerializer,
    StockEntrySerializer,
    StockEntryListSerializer,
    SummarySerializer,
    DashboardStatsSerializer,
    WeeklyTrendSerializer,
)
from .utils import (
    success_response,
    error_response,
    validation_error_response,
)






class RegisterView(APIView):
    """
    POST /api/auth/register/
    Creates a new user account and returns JWT tokens.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            return validation_error_response(serializer.errors)

        user = serializer.save()
        tokens = _get_tokens_for_user(user)

        return success_response(
            {
                'user': UserProfileSerializer(user).data,
                'tokens': tokens,
            },
            status_code=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """
    POST /api/auth/login/
    Authenticates user credentials and returns JWT tokens.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')


        errors = []
        if not username:
            errors.append({'field': 'username', 'message': 'This field is required.'})
        if not password:
            errors.append({'field': 'password', 'message': 'This field is required.'})
        if errors:
            return Response(
                {'error': 'validation_error', 'detail': errors},
                status=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )


        user = _authenticate_user(username, password)
        if user is None:
            return error_response(
                'invalid_credentials',
                'No active account found with the given credentials.',
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = _get_tokens_for_user(user)
        return success_response(
            {
                'user': UserProfileSerializer(user).data,
                'tokens': tokens,
            }
        )


class ProfileView(APIView):
    """
    GET /api/auth/profile/
    Returns the authenticated user's profile.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return success_response(serializer.data)






class StockEntryListCreateView(APIView):
    """
    GET  /api/entries/  — filtered list
    POST /api/entries/  — create new entry
    """
    permission_classes = [IsAuthenticated]



    def get(self, request):
        queryset = StockEntry.objects.all()
        queryset = _apply_entry_filters(queryset, request.query_params)
        queryset = _apply_entry_ordering(queryset, request.query_params)

        serializer = StockEntryListSerializer(queryset, many=True)
        return success_response(
            {
                'count': queryset.count(),
                'results': serializer.data,
            }
        )



    def post(self, request):
        serializer = StockEntrySerializer(data=request.data)
        if not serializer.is_valid():


            if _is_uniqueness_error(serializer.errors):
                return error_response(
                    'conflict',
                    'A stock entry for this warehouse, category, item, and week already exists.',
                    status_code=status.HTTP_409_CONFLICT,
                )
            return validation_error_response(serializer.errors)

        try:
            entry = serializer.save()
        except IntegrityError:
            return error_response(
                'conflict',
                'A stock entry for this warehouse, category, item, and week already exists.',
                status_code=status.HTTP_409_CONFLICT,
            )

        return success_response(
            StockEntrySerializer(entry).data,
            status_code=status.HTTP_201_CREATED,
        )


class StockEntryDetailView(APIView):
    """
    DELETE /api/entries/<id>/  — delete a stock entry
    """
    permission_classes = [IsAuthenticated]

    def get_object(self, pk: int):
        try:
            return StockEntry.objects.get(pk=pk)
        except StockEntry.DoesNotExist:
            return None

    def delete(self, request, pk: int):
        entry = self.get_object(pk)
        if entry is None:
            return error_response(
                'not_found',
                f'No stock entry found with id={pk}.',
                status_code=status.HTTP_404_NOT_FOUND,
            )
        entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)






class SummaryView(APIView):
    """
    GET /api/summary/
    Returns category-wise weekly totals.

    Optional query params:
      - warehouse_id
      - week_number
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        queryset = StockEntry.objects.all()

        warehouse_id = request.query_params.get('warehouse_id')
        week_number  = request.query_params.get('week_number')

        if warehouse_id:
            queryset = queryset.filter(warehouse_id__iexact=warehouse_id)
        if week_number:
            try:
                queryset = queryset.filter(week_number=int(week_number))
            except ValueError:
                return error_response(
                    'bad_request',
                    'week_number must be an integer.',
                    status_code=status.HTTP_400_BAD_REQUEST,
                )


        aggregated = (
            queryset
            .values('category', 'week_number')
            .annotate(
                total_quantity=Sum('quantity'),
                entry_count=Count('id'),
            )
            .order_by('week_number', 'category')
        )


        overall = queryset.aggregate(
            total_quantity=Sum('quantity'),
            entry_count=Count('id'),
        )

        serializer = SummarySerializer(list(aggregated), many=True)

        return success_response(
            {
                'total_quantity': overall['total_quantity'] or 0,
                'total_entries':  overall['entry_count']   or 0,
                'breakdown': serializer.data,
            }
        )






class DashboardStatsView(APIView):
    """
    GET /api/dashboard/stats/
    High-level KPI counts for the overview cards.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = StockEntry.objects.all()

        stats = {
            'total_items':        qs.count(),
            'active_items':       qs.filter(status='active').count(),
            'paused_items':       qs.filter(status='paused').count(),
            'discontinued_items': qs.filter(status='discontinued').count(),
            'total_quantity':     qs.aggregate(total=Sum('quantity'))['total'] or 0,
            'categories_count':   qs.values('category').distinct().count(),
        }

        serializer = DashboardStatsSerializer(stats)
        return success_response(serializer.data)


class DashboardTrendsView(APIView):
    """
    GET /api/dashboard/trends/
    Weekly quantity totals for the trend chart — ordered by week ascending.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        trends = (
            StockEntry.objects
            .values('week_number')
            .annotate(
                total_quantity=Sum('quantity'),
                entry_count=Count('id'),
            )
            .order_by('week_number')
        )

        serializer = WeeklyTrendSerializer(list(trends), many=True)
        return success_response(serializer.data)






class CategoriesView(APIView):
    """
    GET /api/categories/
    Returns the list of valid category choices.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        categories = [
            {'value': c[0], 'label': c[1]}
            for c in Category.choices
        ]
        return success_response(categories)


class RegionsView(APIView):
    """
    GET /api/regions/
    Returns the list of valid region choices.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        regions = [
            {'value': r[0], 'label': r[1]}
            for r in Region.choices
        ]
        return success_response(regions)






def _get_tokens_for_user(user: User) -> dict:
    """Generate JWT access + refresh tokens for a user."""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access':  str(refresh.access_token),
    }


def _authenticate_user(username: str, password: str):
    """
    Try username first, then fall back to email lookup.
    Returns User instance or None.
    """
    from django.contrib.auth import authenticate


    user = authenticate(username=username, password=password)
    if user:
        return user


    try:
        db_user = User.objects.get(email__iexact=username)
        user = authenticate(username=db_user.username, password=password)
        return user
    except User.DoesNotExist:
        return None


def _is_uniqueness_error(errors: dict) -> bool:
    """
    Return True when the only error in the serializer is the
    UniqueTogetherValidator non-field error (keyed as 'non_field_errors').
    """
    non_field = errors.get('non_field_errors', [])
    if non_field and len(errors) == 1:
        msg = str(non_field[0]).lower()
        return 'already exists' in msg or 'unique' in msg
    return False


def _apply_entry_filters(queryset, params):
    """Apply URL query param filters to the StockEntry queryset."""

    warehouse_id = params.get('warehouse_id')
    category     = params.get('category')
    region       = params.get('region')
    week_number  = params.get('week_number')
    entry_status = params.get('status')
    min_quantity = params.get('min_quantity')
    search       = params.get('search')

    if warehouse_id:
        queryset = queryset.filter(warehouse_id__icontains=warehouse_id)

    if category:
        queryset = queryset.filter(category__iexact=category)

    if region:
        queryset = queryset.filter(region__iexact=region)

    if week_number:
        try:
            queryset = queryset.filter(week_number=int(week_number))
        except ValueError:
            pass

    if entry_status:
        queryset = queryset.filter(status__iexact=entry_status)

    if min_quantity:
        try:
            queryset = queryset.filter(quantity__gte=int(min_quantity))
        except ValueError:
            pass

    if search:
        queryset = queryset.filter(
            Q(item_name__icontains=search)
            | Q(warehouse_id__icontains=search)
            | Q(recorded_by__icontains=search)
        )

    return queryset


def _apply_entry_ordering(queryset, params):
    """Apply ordering from the `ordering` query param."""
    ALLOWED_ORDERINGS = {
        'created_at', '-created_at',
        'updated_at', '-updated_at',
        'week_number', '-week_number',
        'quantity',    '-quantity',
        'target',      '-target',
        'item_name',   '-item_name',
        'category',    '-category',
        'warehouse_id','-warehouse_id',
    }
    ordering = params.get('ordering', '-created_at')
    if ordering not in ALLOWED_ORDERINGS:
        ordering = '-created_at'
    return queryset.order_by(ordering)
