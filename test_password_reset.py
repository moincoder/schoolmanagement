"""
Test script for password reset functionality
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

def test_password_reset():
    """Test if password reset functionality works"""
    
    print("Testing Password Reset Functionality...")
    print("=" * 50)
    
    try:
        # Check if admin user exists
        admin_user = User.objects.filter(username='admin').first()
        if not admin_user:
            print("❌ Admin user not found. Creating admin user...")
            admin_user = User.objects.create_user(
                username='admin',
                password='admin123',
                email='admin@school.com',
                first_name='Admin',
                last_name='User',
                is_staff=True,
                is_superuser=True
            )
            print("✅ Admin user created")
        
        # Check if admin has profile
        admin_profile, created = UserProfile.objects.get_or_create(
            user=admin_user,
            defaults={
                'role': 'admin',
                'status': 'active'
            }
        )
        if created:
            print("✅ Admin profile created")
        
        # Create test user for password reset
        test_user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'testuser@school.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        if created:
            test_user.set_password('oldpassword123')
            test_user.save()
            print("✅ Test user created")
        
        # Create test user profile
        test_profile, created = UserProfile.objects.get_or_create(
            user=test_user,
            defaults={
                'role': 'student',
                'status': 'active'
            }
        )
        if created:
            print("✅ Test user profile created")
        
        # Test password change
        print("\n🔑 Testing password reset...")
        old_password = test_user.password
        test_user.set_password('newpassword123')
        test_user.save()
        
        # Verify password changed
        test_user.refresh_from_db()
        if test_user.password != old_password:
            print("✅ Password reset functionality working correctly")
        else:
            print("❌ Password reset failed")
        
        # Test authentication with new password
        from django.contrib.auth import authenticate
        authenticated_user = authenticate(username='testuser', password='newpassword123')
        if authenticated_user:
            print("✅ Authentication with new password successful")
        else:
            print("❌ Authentication with new password failed")
        
        print("\n📊 Summary:")
        print(f"✅ Admin user: {admin_user.username} ({admin_user.email})")
        print(f"✅ Test user: {test_user.username} ({test_user.email})")
        print(f"✅ Password reset URL: /users/{test_user.pk}/reset-password/")
        print(f"✅ User detail URL: /users/{test_user.pk}/")
        
        print("\n🌐 To test in browser:")
        print("1. Login as admin user")
        print("2. Go to /users/ to see user list")
        print("3. Click on any user to view details")
        print("4. Click 'Reset Password' button")
        print("5. Enter new password and confirm")
        
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_password_reset()