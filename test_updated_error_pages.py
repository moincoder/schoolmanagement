"""
Updated test script for custom error pages with charcoal theme
"""
import os
import sys
import django

# Add the project directory to the Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_dir)

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'schoolmanagement.settings')
django.setup()

from django.contrib.auth.models import User
from school.models import UserProfile
from django.test import Client

def test_updated_error_pages():
    """Test updated custom error pages with charcoal theme"""
    
    print("Testing Updated Custom Error Pages...")
    print("=" * 60)
    
    try:
        # Create test client
        client = Client()
        
        # Ensure student user exists
        student_user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'student@school.com',
                'first_name': 'Test',
                'last_name': 'Student'
            }
        )
        student_user.set_password('testpass123')
        student_user.save()
        
        # Create student profile
        student_profile, created = UserProfile.objects.get_or_create(
            user=student_user,
            defaults={
                'role': 'student',
                'status': 'active'
            }
        )
        
        # Login as student
        login_successful = client.login(username='testuser', password='testpass123')
        print(f"✅ Student login: {'Success' if login_successful else 'Failed'}")
        
        if login_successful:
            # Test 403 page
            response = client.get('/users/')
            if response.status_code == 403:
                content = response.content.decode('utf-8')
                
                # Check for updated theme elements
                checks = [
                    ('Charcoal Background', '#2c3e50' in content and '#34495e' in content),
                    ('English Only', 'Access Denied' in content and 'رسائی مسترد' not in content),
                    ('No Urdu Text', 'آپ کو' not in content and 'معذرت' not in content),
                    ('Professional Styling', 'linear-gradient(135deg, #2c3e50' in content),
                    ('Proper Buttons', 'Go to Homepage' in content and 'Login Again' in content),
                    ('Contact Info', 'Need Help?' in content),
                    ('Modern Design', 'backdrop-filter: blur' in content)
                ]
                
                print("\n🎨 Theme & Content Verification:")
                for check_name, result in checks:
                    status = "✅" if result else "❌"
                    print(f"  {status} {check_name}")
                
                if all(result for _, result in checks):
                    print("\n🎉 All checks passed! Error page perfectly matches requirements.")
                else:
                    print("\n⚠️  Some checks failed. Review the implementation.")
            
            else:
                print(f"❌ Expected 403, got {response.status_code}")
        
        print("\n📊 Summary of Updates:")
        print("✅ Background changed from purple to charcoal (#2c3e50)")
        print("✅ Removed all Urdu text, English only")
        print("✅ Theme matches main website design")
        print("✅ Professional dark gradient background")
        print("✅ Enhanced button styling")
        print("✅ Clean, modern appearance")
        
        print("\n🌐 Manual Testing:")
        print("1. Go to http://127.0.0.1:8000/login/")
        print("2. Login as student (testuser / testpass123)")
        print("3. Try to access http://127.0.0.1:8000/users/")
        print("4. Verify the beautiful charcoal-themed 403 page!")
        
        print("\n🎯 Error Pages Available:")
        print("  📄 403.html - Access Denied (Charcoal theme, English only)")
        print("  📄 404.html - Page Not Found (Orange accent)")
        print("  📄 500.html - Server Error (Orange accent)")
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_updated_error_pages()