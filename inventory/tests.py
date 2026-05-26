"""
inventory/tests.py
------------------
Comprehensive test suite for the PortPulse Inventory Dashboard API.

Test categories:
  - Auth (register, login, profile)
  - StockEntry creation (valid, missing fields, invalid choices, constraints)
  - List/filtering
  - Summary endpoint
  - Delete endpoint
  - Dashboard endpoints

Run with:
  python manage.py test inventory --verbosity=2
"""

from django.urls import reverse
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import StockEntry






class BaseAPITestCase(APITestCase):
    """
    Base class providing:
      - A default authenticated user
      - Helper for creating stock entries
      - Auth header injection
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='TestPass@123',
            email='test@portpulse.io',
        )
        self._authenticate()

    def _authenticate(self, user=None):
        """Inject JWT Bearer token into the test client."""
        target = user or self.user
        refresh = RefreshToken.for_user(target)
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}'
        )

    def _make_entry(self, **overrides) -> StockEntry:
        """Factory for creating a valid StockEntry in the DB."""
        defaults = {
            'warehouse_id': 'WH-NORTH',
            'category':     'Electronics',
            'item_name':    'Laptop',
            'region':       'North',
            'week_number':  10,
            'quantity':     100,
            'target':       200,
            'unit':         'units',
            'status':       'active',
            'recorded_by':  'admin',
        }
        defaults.update(overrides)
        return StockEntry.objects.create(**defaults)

    def _valid_payload(self, **overrides) -> dict:
        """Return a valid POST payload for /api/entries/."""
        defaults = {
            'warehouse_id': 'WH-SOUTH',
            'category':     'Textiles',
            'item_name':    'Cotton Roll',
            'region':       'South',
            'week_number':  5,
            'quantity':     50,
            'target':       100,
            'unit':         'kg',
            'status':       'active',
            'recorded_by':  'operator_01',
        }
        defaults.update(overrides)
        return defaults






class RegisterTests(APITestCase):

    URL = '/api/auth/register/'

    def test_register_success(self):
        """Valid registration creates user and returns tokens."""
        payload = {
            'username':   'newuser',
            'email':      'new@portpulse.io',
            'password':   'StrongPass@99',
            'password2':  'StrongPass@99',
            'first_name': 'Port',
            'last_name':  'Pulse',
        }
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', res.data['data'])
        self.assertIn('access', res.data['data']['tokens'])
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_register_password_mismatch(self):
        """Mismatched passwords → 422."""
        payload = {
            'username':  'baduser',
            'email':     'bad@portpulse.io',
            'password':  'StrongPass@99',
            'password2': 'WrongPass@99',
        }
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(res.data['error'], 'validation_error')

    def test_register_duplicate_email(self):
        """Duplicate email → 422."""
        User.objects.create_user(
            username='existing', password='Pass@123', email='dup@portpulse.io'
        )
        payload = {
            'username':  'newone',
            'email':     'dup@portpulse.io',
            'password':  'StrongPass@99',
            'password2': 'StrongPass@99',
        }
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)

    def test_register_missing_fields(self):
        """Missing required fields → 422."""
        res = self.client.post(self.URL, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(res.data['error'], 'validation_error')


class LoginTests(APITestCase):

    URL = '/api/auth/login/'

    def setUp(self):
        self.user = User.objects.create_user(
            username='loginuser', password='TestPass@123', email='login@portpulse.io'
        )

    def test_login_success_username(self):
        """Valid username + password → 200 with tokens."""
        res = self.client.post(
            self.URL, {'username': 'loginuser', 'password': 'TestPass@123'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data['data']['tokens'])

    def test_login_success_email(self):
        """Login with email instead of username → 200."""
        res = self.client.post(
            self.URL, {'username': 'login@portpulse.io', 'password': 'TestPass@123'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_login_wrong_password(self):
        """Wrong password → 401."""
        res = self.client.post(
            self.URL, {'username': 'loginuser', 'password': 'Wrong@999'}, format='json'
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_missing_fields(self):
        """Missing username and password → 422."""
        res = self.client.post(self.URL, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)


class ProfileTests(BaseAPITestCase):

    URL = '/api/auth/profile/'

    def test_get_profile_authenticated(self):
        """Authenticated user can fetch profile."""
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['username'], self.user.username)

    def test_get_profile_unauthenticated(self):
        """No token → 401."""
        self.client.credentials()
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)






class StockEntryCreateTests(BaseAPITestCase):

    URL = '/api/entries/'

    def test_create_valid_entry(self):
        """Valid payload → 201 with entry data."""
        res = self.client.post(self.URL, self._valid_payload(), format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(res.data['data']['item_name'], 'Cotton Roll')

    def test_create_missing_required_fields(self):
        """Empty payload → 422 with field-level errors."""
        res = self.client.post(self.URL, {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(res.data['error'], 'validation_error')
        fields = [e['field'] for e in res.data['detail']]
        self.assertIn('warehouse_id', fields)
        self.assertIn('item_name',    fields)

    def test_create_invalid_category(self):
        """Invalid category choice → 422."""
        payload = self._valid_payload(category='InvalidCat')
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        fields = [e['field'] for e in res.data['detail']]
        self.assertIn('category', fields)

    def test_create_invalid_week_number_too_high(self):
        """week_number > 52 → 422."""
        payload = self._valid_payload(week_number=99)
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        fields = [e['field'] for e in res.data['detail']]
        self.assertIn('week_number', fields)

    def test_create_invalid_week_number_zero(self):
        """week_number = 0 → 422."""
        payload = self._valid_payload(week_number=0)
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)

    def test_create_negative_quantity(self):
        """Negative quantity → 422."""
        payload = self._valid_payload(quantity=-5)
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        fields = [e['field'] for e in res.data['detail']]
        self.assertIn('quantity', fields)

    def test_create_zero_target(self):
        """target = 0 → 422 (must be > 0)."""
        payload = self._valid_payload(target=0)
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)

    def test_create_invalid_warehouse_id_lowercase(self):
        """Lowercase warehouse_id → 422."""
        payload = self._valid_payload(warehouse_id='wh-north')
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)

    def test_create_duplicate_entry(self):
        """Duplicate (warehouse_id, category, item_name, week_number) → 409."""
        self._make_entry(
            warehouse_id='WH-EAST',
            category='Pharma',
            item_name='Paracetamol',
            week_number=7,
        )
        payload = self._valid_payload(
            warehouse_id='WH-EAST',
            category='Pharma',
            item_name='Paracetamol',
            week_number=7,
        )
        res = self.client.post(self.URL, payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(res.data['error'], 'conflict')

    def test_create_unauthenticated(self):
        """No token → 401."""
        self.client.credentials()
        res = self.client.post(self.URL, self._valid_payload(), format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)






class StockEntryFilterTests(BaseAPITestCase):

    URL = '/api/entries/'

    def setUp(self):
        super().setUp()

        self._make_entry(warehouse_id='WH-NORTH', category='Electronics', item_name='Laptop',    week_number=1,  status='active',  region='North', quantity=100)
        self._make_entry(warehouse_id='WH-SOUTH', category='Textiles',    item_name='Cotton',    week_number=2,  status='paused',  region='South', quantity=50)
        self._make_entry(warehouse_id='WH-EAST',  category='Pharma',      item_name='Aspirin',   week_number=3,  status='active',  region='East',  quantity=200)
        self._make_entry(warehouse_id='WH-WEST',  category='Chemicals',   item_name='Acid',      week_number=3,  status='discontinued', region='West', quantity=10)

    def test_filter_by_warehouse_id(self):
        res = self.client.get(self.URL, {'warehouse_id': 'WH-NORTH'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 1)
        self.assertEqual(res.data['data']['results'][0]['warehouse_id'], 'WH-NORTH')

    def test_filter_by_category(self):
        res = self.client.get(self.URL, {'category': 'Textiles'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 1)

    def test_filter_by_region(self):
        res = self.client.get(self.URL, {'region': 'East'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 1)

    def test_filter_by_status(self):
        res = self.client.get(self.URL, {'status': 'active'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 2)

    def test_filter_by_week_number(self):
        res = self.client.get(self.URL, {'week_number': 3})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 2)

    def test_filter_by_min_quantity(self):
        res = self.client.get(self.URL, {'min_quantity': 100})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 2)

    def test_search_by_item_name(self):
        res = self.client.get(self.URL, {'search': 'Laptop'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['count'], 1)

    def test_ordering_by_quantity_asc(self):
        res = self.client.get(self.URL, {'ordering': 'quantity'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        quantities = [r['quantity'] for r in res.data['data']['results']]
        self.assertEqual(quantities, sorted(quantities))

    def test_list_returns_fulfilment_pct(self):
        """List serializer must include computed fulfilment_pct."""
        res = self.client.get(self.URL)
        self.assertIn('fulfilment_pct', res.data['data']['results'][0])






class SummaryTests(BaseAPITestCase):

    URL = '/api/summary/'

    def setUp(self):
        super().setUp()
        self._make_entry(warehouse_id='WH-NORTH', category='Electronics', item_name='Laptop',  week_number=1, quantity=100)
        self._make_entry(warehouse_id='WH-NORTH', category='Electronics', item_name='Phone',   week_number=1, quantity=80)
        self._make_entry(warehouse_id='WH-SOUTH', category='Textiles',    item_name='Cotton',  week_number=2, quantity=50)

    def test_summary_returns_breakdown(self):
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data['data']
        self.assertIn('total_quantity', data)
        self.assertIn('breakdown', data)
        self.assertEqual(data['total_quantity'], 230)

    def test_summary_filter_by_warehouse(self):
        res = self.client.get(self.URL, {'warehouse_id': 'WH-NORTH'})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['total_quantity'], 180)

    def test_summary_filter_by_week(self):
        res = self.client.get(self.URL, {'week_number': 2})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['data']['total_quantity'], 50)

    def test_summary_unauthenticated(self):
        self.client.credentials()
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)






class StockEntryDeleteTests(BaseAPITestCase):

    def test_delete_existing_entry(self):
        entry = self._make_entry()
        url = f'/api/entries/{entry.pk}/'
        res = self.client.delete(url)
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(StockEntry.objects.filter(pk=entry.pk).exists())

    def test_delete_nonexistent_entry(self):
        res = self.client.delete('/api/entries/99999/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(res.data['error'], 'not_found')

    def test_delete_unauthenticated(self):
        entry = self._make_entry()
        self.client.credentials()
        url = f'/api/entries/{entry.pk}/'
        res = self.client.delete(url)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)






class DashboardStatsTests(BaseAPITestCase):

    URL = '/api/dashboard/stats/'

    def setUp(self):
        super().setUp()
        self._make_entry(status='active',       week_number=1, quantity=100)
        self._make_entry(status='paused',       item_name='Shirt', category='Textiles', week_number=2, quantity=50)
        self._make_entry(status='discontinued', item_name='OldItem', category='Chemicals', week_number=3, quantity=20)

    def test_stats_returns_all_keys(self):
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.data['data']
        for key in ['total_items', 'active_items', 'paused_items', 'discontinued_items',
                    'total_quantity', 'categories_count']:
            self.assertIn(key, data)

    def test_stats_counts_correct(self):
        res = self.client.get(self.URL)
        data = res.data['data']
        self.assertEqual(data['total_items'],        3)
        self.assertEqual(data['active_items'],       1)
        self.assertEqual(data['paused_items'],       1)
        self.assertEqual(data['discontinued_items'], 1)
        self.assertEqual(data['total_quantity'],     170)


class DashboardTrendsTests(BaseAPITestCase):

    URL = '/api/dashboard/trends/'

    def setUp(self):
        super().setUp()
        self._make_entry(week_number=1, quantity=100)
        self._make_entry(item_name='Phone', category='Textiles', week_number=2, quantity=80)

    def test_trends_returns_list(self):
        res = self.client.get(self.URL)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIsInstance(res.data['data'], list)

    def test_trends_ordered_by_week(self):
        res = self.client.get(self.URL)
        weeks = [item['week_number'] for item in res.data['data']]
        self.assertEqual(weeks, sorted(weeks))






class MetadataTests(BaseAPITestCase):

    def test_categories_endpoint(self):
        res = self.client.get('/api/categories/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        values = [c['value'] for c in res.data['data']]
        self.assertIn('Electronics', values)
        self.assertIn('Pharma',      values)
        self.assertEqual(len(values), 5)

    def test_regions_endpoint(self):
        res = self.client.get('/api/regions/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        values = [r['value'] for r in res.data['data']]
        self.assertIn('North', values)
        self.assertIn('West',  values)
        self.assertEqual(len(values), 4)
