#!/usr/bin/env python
"""
Test script for authentication redirect functionality
Tests that logged-in users cannot access login/signup pages
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.contrib.messages import get_messages

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'schoolmanagement.settings')
django.setup()

class AuthRedirectTest(TestCase):
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
        
    def test_anonymous_user_can_access_login_page(self):
        """Test that anonymous users can access login page"""
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Login')
        
    def test_anonymous_user_can_access_signup_page(self):
        """Test that anonymous users can access signup page"""
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign Up')
        
    def test_logged_in_user_redirected_from_login_page(self):
        """Test that logged-in users are redirected away from login page"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Try to access login page
        response = self.client.get(reverse('login'))
        
        # Should be redirected to home page
        self.assertRedirects(response, reverse('home'))
        
    def test_logged_in_user_redirected_from_signup_page(self):
        """Test that logged-in users are redirected away from signup page"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Try to access signup page
        response = self.client.get(reverse('signup'))
        
        # Should be redirected to home page
        self.assertRedirects(response, reverse('home'))
        
    def test_redirect_includes_message(self):
        """Test that redirect includes an informative message"""
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Try to access login page
        response = self.client.get(reverse('login'), follow=True)
        
        # Check that the redirect includes a message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('already logged in' in str(message) for message in messages))
        
    def test_successful_login_shows_welcome_message(self):
        """Test that successful login shows welcome message"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'testpass123'
        }, follow=True)
        
        # Should be redirected to home
        self.assertRedirects(response, reverse('home'))
        
        # Should contain welcome message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Welcome back' in str(message) for message in messages))
        
    def test_failed_login_shows_error_message(self):
        """Test that failed login shows error message"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        
        # Should stay on login page
        self.assertEqual(response.status_code, 200)
        
        # Should contain error message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any('Invalid username or password' in str(message) for message in messages))

def run_tests():
    """Run the authentication redirect tests"""
    import unittest
    
    # Create test suite
    suite = unittest.TestLoader().loadTestsFromTestCase(AuthRedirectTest)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print("AUTHENTICATION REDIRECT TEST SUMMARY")
    print(f"{'='*50}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    
    if result.failures:
        print(f"\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
            
    if result.errors:
        print(f"\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    if result.wasSuccessful():
        print(f"\n✅ All authentication redirect tests passed!")
        return True
    else:
        print(f"\n❌ Some tests failed!")
        return False

if __name__ == '__main__':
    print("🔐 Testing Authentication Redirect Functionality...")
    print("="*60)
    success = run_tests()
    sys.exit(0 if success else 1)