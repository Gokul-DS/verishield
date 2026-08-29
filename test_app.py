import os
import sys
import unittest
from app import app
from database import query_db, execute_db
from screening import screen_document, is_ocr_available, calculate_risk_score

class TestVeriShieldApp(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        self.client = app.test_client()

    def test_public_routes(self):
        # 1. Test Home page
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'VeriShield', response.data)
        self.assertIn(b'Identity & Document Screening', response.data)

        # 2. Test About page
        response = self.client.get('/about')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'About VeriShield', response.data)

    def test_authentication_and_protected_flow(self):
        # Unauthenticated access to dashboard should redirect to login
        res = self.client.get('/dashboard', follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login', res.headers['Location'])

        # Login with valid demo credentials
        res = self.client.post('/login', data={
            'username': 'admin',
            'password': 'admin123'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Screening Dashboard', res.data)

        # Access Dashboard
        res = self.client.get('/dashboard')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Total Screenings', res.data)

        # Access Screening Form
        res = self.client.get('/screening')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Candidate & Document Screening', res.data)

        # Submit Screening Form with Demo Sample
        res = self.client.post('/screening', data={
            'full_name': 'Alex Morgan',
            'dob': '1995-05-15',
            'gender': 'Male',
            'document_type': 'Driving Licence',
            'document_number': 'DL-9876543210',
            'use_demo_sample': 'true'
        }, follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Screening Result #', res.data)
        self.assertIn(b'Alex Morgan', res.data)
        self.assertIn(b'DL-9876543210', res.data)

        # Check History page
        res = self.client.get('/history')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Alex Morgan', res.data)

        # Check Settings page
        res = self.client.get('/settings')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Account Security', res.data)

        # Logout
        res = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'Staff Sign In', res.data)

    def test_screening_engine_direct(self):
        sample_path = os.path.join(os.path.dirname(__file__), 'static', 'demo', 'sample_id.png')
        candidate = {
            'full_name': 'Alex Morgan',
            'dob': '1995-05-15',
            'gender': 'Male',
            'document_type': 'Driving Licence',
            'document_number': 'DL-9876543210'
        }
        result = screen_document(candidate, sample_path, existing_count=0)
        self.assertIn('risk_score', result)
        self.assertIn('risk_level', result)
        self.assertIn('recommendation', result)
        self.assertIn('indicators', result)
        self.assertLessEqual(result['risk_score'], 100)
        self.assertGreaterEqual(result['risk_score'], 0)

if __name__ == '__main__':
    unittest.main()
