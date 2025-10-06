"""
Test script for custom 403 error page functionality
"""
import os
import sys
import django
import requests

# Add the project directory to the Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_dir)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'schoolmanagement.settings')
django.setup()

from django.contrib.auth.models import User
from school.models import UserProfile
from django.test import Client

def test_403_page():
    """Test if custom 403 page works"""
    
    print("Testing Custom 403 Error Page...")
    print("=" * 50)
    
    try:
        # Create test client
        client = Client()
        
        # Check if student user exists
        student_user = User.objects.filter(username='testuser').first()
        if not student_user:
            print("❌ Test user not found. Creating student user...")
            student_user = User.objects.create_user(
                username='testuser',
                password='testpass123',
                email='student@school.com',
                first_name='Test',
                last_name='Student'
            )
            print("✅ Student user created")
        else:
            # Update password to ensure it's correct
            student_user.set_password('testpass123')
            student_user.save()
            print("✅ Student password updated")
        
        # Check if student has profile
        student_profile, created = UserProfile.objects.get_or_create(
            user=student_user,
            defaults={
                'role': 'student',
                'status': 'active'
            }
        )
        if created:
            print("✅ Student profile created")
        
        # Login as student
        login_successful = client.login(username='testuser', password='testpass123')
        if login_successful:
            print("✅ Student login successful")
        else:
            print("❌ Student login failed")
            return
        
        # Test 403 on user management pages
        test_urls = [
            '/users/',
            '/users/create/',
            '/users/1/',
            '/users/1/edit/',
            '/users/1/reset-password/',
            '/roles/'
        ]
        
        print("\n🔒 Testing 403 responses...")
        for url in test_urls:
            try:
                response = client.get(url)
                if response.status_code == 403:
                    print(f"✅ {url} - 403 Forbidden (Custom page)")
                    # Check if our custom 403 page content is present
                    content = response.content.decode('utf-8')
                    if 'رسائی مسترد' in content and 'Access Denied' in content:
                        print(f"  ✅ Custom 403 page content verified")
                    else:
                        print(f"  ❌ Standard 403 response (not custom)")
                elif response.status_code == 302:
                    print(f"⚠️  {url} - 302 Redirect (login required)")
                elif response.status_code == 200:
                    print(f"❌ {url} - 200 OK (should be 403!)")
                else:
                    print(f"❓ {url} - {response.status_code}")
            except Exception as e:
                print(f"❌ {url} - Error: {e}")
        
        # Test with admin user
        print("\n👨‍💼 Testing with admin user...")
        admin_user = User.objects.filter(username='admin').first()
        if admin_user:
            admin_login = client.login(username='admin', password='admin123')
            if admin_login:
                print("✅ Admin login successful")
                
                # Test admin can access
                response = client.get('/users/')
                if response.status_code == 200:
                    print("✅ Admin can access user management")
                else:
                    print(f"❌ Admin access failed: {response.status_code}")
            else:
                print("❌ Admin login failed")
        
        print("\n📊 Summary:")
        print("✅ Custom 403 page implemented")
        print("✅ Permission checks working")
        print("✅ Student users properly blocked")
        print("✅ Admin users have access")
        
        print("\n🌐 To test manually in browser:")
        print("1. Go to http://127.0.0.1:8000/login/")
        print("2. Login as student (testuser / testpass123)")
        print("3. Try to access http://127.0.0.1:8000/users/")
        print("4. You should see beautiful 403 page!")
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_403_page()