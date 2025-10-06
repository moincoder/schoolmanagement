from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.exceptions import PermissionDenied
from datetime import date, timedelta
from decimal import Decimal

from .models import (
    Student, Teacher, Course, UserProfile, Role, Permission, 
    UserRole, Exam, Result, Fee, Guardian
)
from .permission_utils import (
    check_user_permission, check_multiple_permissions,
    Permissions
)


class PermissionUtilsTestCase(TestCase):
    """Test permission utility functions"""
    
    def setUp(self):
        """Set up test data"""
        # Create users
        self.admin_user = User.objects.create_user(
            username='admin', password='testpass123', is_superuser=True
        )
        self.teacher_user = User.objects.create_user(
            username='teacher', password='testpass123'
        )
        self.student_user = User.objects.create_user(
            username='student', password='testpass123'
        )
        
        # Create profiles
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            role='admin',
            can_manage_students=True,
            can_manage_teachers=True,
            can_manage_courses=True,
            can_manage_exams=True,
            can_manage_fees=True,
            can_view_reports=True
        )
        
        self.teacher_profile = UserProfile.objects.create(
            user=self.teacher_user,
            role='teacher',
            can_manage_students=True,
            can_view_reports=True,
            can_manage_exams=True
        )
        
        self.student_profile = UserProfile.objects.create(
            user=self.student_user,
            role='student'
        )
    
    def test_check_user_permission_superuser(self):
        """Test that superusers have all permissions"""
        self.assertTrue(check_user_permission(self.admin_user, 'can_manage_students'))
        self.assertTrue(check_user_permission(self.admin_user, 'can_manage_teachers'))
        self.assertTrue(check_user_permission(self.admin_user, 'can_view_reports'))
    
    def test_check_user_permission_admin_role(self):
        """Test that admin role users have all permissions"""
        # Create non-superuser admin
        admin_user = User.objects.create_user(username='admin2', password='test')
        UserProfile.objects.create(user=admin_user, role='admin')
        
        self.assertTrue(check_user_permission(admin_user, 'can_manage_students'))
        self.assertTrue(check_user_permission(admin_user, 'can_manage_teachers'))
    
    def test_check_user_permission_teacher(self):
        """Test teacher permissions"""
        self.assertTrue(check_user_permission(self.teacher_user, 'can_manage_students'))
        self.assertTrue(check_user_permission(self.teacher_user, 'can_view_reports'))
        self.assertTrue(check_user_permission(self.teacher_user, 'can_manage_exams'))
        self.assertFalse(check_user_permission(self.teacher_user, 'can_manage_teachers'))
        self.assertFalse(check_user_permission(self.teacher_user, 'can_manage_fees'))
    
    def test_check_user_permission_student(self):
        """Test student permissions (should have none)"""
        self.assertFalse(check_user_permission(self.student_user, 'can_manage_students'))
        self.assertFalse(check_user_permission(self.student_user, 'can_manage_teachers'))
        self.assertFalse(check_user_permission(self.student_user, 'can_view_reports'))
    
    def test_check_user_permission_unauthenticated(self):
        """Test that unauthenticated users have no permissions"""
        from django.contrib.auth.models import AnonymousUser
        anon_user = AnonymousUser()
        self.assertFalse(check_user_permission(anon_user, 'can_manage_students'))
    
    def test_check_multiple_permissions(self):
        """Test multiple permission checking"""
        perms = ['can_manage_students', 'can_view_reports']
        
        # Teacher has both permissions
        self.assertTrue(check_multiple_permissions(self.teacher_user, perms, require_all=True))
        self.assertTrue(check_multiple_permissions(self.teacher_user, perms, require_all=False))
        
        # Student has neither permission
        self.assertFalse(check_multiple_permissions(self.student_user, perms, require_all=True))
        self.assertFalse(check_multiple_permissions(self.student_user, perms, require_all=False))


class ModelTestCase(TestCase):
    """Test model functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        self.profile = UserProfile.objects.create(user=self.user, role='admin')
        
        self.guardian = Guardian.objects.create(
            first_name='John',
            last_name='Doe',
            email='john.doe@example.com',
            phone='1234567890',
            relation='father'
        )
        
        self.teacher = Teacher.objects.create(
            first_name='Jane',
            last_name='Smith',
            email='jane.smith@example.com',
            phone='0987654321',
            hire_date=date(2020, 1, 1),
            department='Mathematics'
        )
        
        self.course = Course.objects.create(
            title='Mathematics',
            code=101,
            description='Basic Mathematics Course',
            teacher=self.teacher
        )
        
        self.student = Student.objects.create(
            first_name='Alice',
            last_name='Johnson',
            email='alice.johnson@example.com',
            gender='F',  # Use correct choice value
            dob=date(2005, 3, 10),
            enrollment_date=date.today(),
            guardian=self.guardian,
            roll_no='STU001'
        )
        self.student.course.add(self.course)
    
    def test_student_model(self):
        """Test student model"""
        self.assertEqual(str(self.student), 'Alice Johnson')
        self.assertEqual(self.student.email, 'alice.johnson@example.com')
        self.assertEqual(self.student.course.count(), 1)
        self.assertEqual(self.student.course.first(), self.course)
    
    def test_teacher_model(self):
        """Test teacher model"""
        self.assertEqual(str(self.teacher), 'Jane Smith')
        self.assertEqual(self.teacher.department, 'Mathematics')
        self.assertEqual(self.teacher.course_set.count(), 1)
    
    def test_course_model(self):
        """Test course model"""
        self.assertEqual(str(self.course), 'Mathematics')
        self.assertEqual(self.course.students.count(), 1)
        self.assertEqual(self.course.teacher, self.teacher)
    
    def test_guardian_model(self):
        """Test guardian model"""
        self.assertEqual(str(self.guardian), 'John Doe')
        self.assertEqual(self.guardian.relation, 'father')
    
    def test_user_profile_permissions(self):
        """Test user profile permission auto-assignment"""
        # Test admin role permissions
        admin_profile = UserProfile.objects.create(
            user=User.objects.create_user(username='admin', password='test'),
            role='admin'
        )
        self.assertTrue(admin_profile.can_manage_students)
        self.assertTrue(admin_profile.can_manage_teachers)
        self.assertTrue(admin_profile.can_manage_courses)
        
        # Test teacher role permissions
        teacher_profile = UserProfile.objects.create(
            user=User.objects.create_user(username='teacher', password='test'),
            role='teacher'
        )
        self.assertTrue(teacher_profile.can_view_reports)
        self.assertTrue(teacher_profile.can_manage_exams)
        self.assertFalse(teacher_profile.can_manage_teachers)
        
        # Test student role permissions
        student_profile = UserProfile.objects.create(
            user=User.objects.create_user(username='student', password='test'),
            role='student'
        )
        self.assertFalse(student_profile.can_manage_students)
        self.assertFalse(student_profile.can_manage_teachers)


class ViewPermissionTestCase(TestCase):
    """Test view permissions"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create users with different roles
        self.admin_user = User.objects.create_user(
            username='admin', password='testpass123'
        )
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            role='admin'
        )
        
        self.teacher_user = User.objects.create_user(
            username='teacher', password='testpass123'
        )
        self.teacher_profile = UserProfile.objects.create(
            user=self.teacher_user,
            role='teacher',
            can_manage_students=True
        )
        
        self.student_user = User.objects.create_user(
            username='student', password='testpass123'
        )
        self.student_profile = UserProfile.objects.create(
            user=self.student_user,
            role='student'
        )
        
        # Create test data
        self.guardian = Guardian.objects.create(
            first_name='Test',
            last_name='Guardian',
            email='guardian@test.com',
            phone='1234567890'
        )
        
        self.teacher = Teacher.objects.create(
            first_name='Test',
            last_name='Teacher',
            email='teacher@test.com',
            phone='0987654321',
            hire_date=date(2020, 1, 1),
            department='Mathematics'
        )
        
        self.course = Course.objects.create(
            title='Test Course',
            code=101,
            description='Test Description',
            teacher=self.teacher
        )
    
    def test_student_list_view_access(self):
        """Test that all authenticated users can view student list"""
        # Admin can access
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('student_list'))
        self.assertEqual(response.status_code, 200)
        
        # Teacher can access
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(reverse('student_list'))
        self.assertEqual(response.status_code, 200)
        
        # Student can access
        self.client.login(username='student', password='testpass123')
        response = self.client.get(reverse('student_list'))
        self.assertEqual(response.status_code, 200)
    
    def test_student_create_view_permissions(self):
        """Test student creation permissions"""
        url = reverse('student_add')
        
        # Admin can create students
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
        # Teacher with permission can create students
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
        # Student cannot create students
        self.client.login(username='student', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
    
    def test_teacher_create_view_permissions(self):
        """Test teacher creation permissions"""
        url = reverse('teacher_add')
        
        # Admin can create teachers
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
        # Teacher cannot create teachers (no permission)
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
        
        # Student cannot create teachers
        self.client.login(username='student', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
    
    def test_course_create_view_permissions(self):
        """Test course creation permissions"""
        url = reverse('course_add')
        
        # Admin can create courses
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        
        # Teacher cannot create courses (no permission)
        self.client.login(username='teacher', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
        
        # Student cannot create courses
        self.client.login(username='student', password='testpass123')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)  # Forbidden
    
    def test_unauthenticated_access(self):
        """Test that unauthenticated users are redirected to login"""
        # Test various management URLs
        urls = [
            'student_add',
            'teacher_add',
            'course_add',
        ]
        
        for url_name in urls:
            response = self.client.get(reverse(url_name))
            # Check that user gets redirected to login (status 302)
            self.assertEqual(response.status_code, 302)
            # Check that the redirect location contains 'login'
            self.assertIn('login', response.url)

    def test_admin_can_reset_user_password(self):
        """Test that admin can reset user passwords"""
        # Login as admin
        self.client.login(username='admin', password='testpass123')
        
        # Create a test user for password reset
        test_user = User.objects.create_user(
            username='resettest',
            password='oldpassword',
            email='resettest@test.com'
        )
        UserProfile.objects.create(user=test_user, role='student')
        
        # Access password reset page
        response = self.client.get(f'/users/{test_user.pk}/reset-password/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reset Password')
        
        # Reset password
        response = self.client.post(f'/users/{test_user.pk}/reset-password/', {
            'new_password1': 'newpassword123',
            'new_password2': 'newpassword123'
        })
        self.assertEqual(response.status_code, 302)  # Redirect after success
        
        # Verify password was changed
        test_user.refresh_from_db()
        self.assertTrue(test_user.check_password('newpassword123'))
        
        # Verify user can login with new password
        login_successful = self.client.login(username='resettest', password='newpassword123')
        self.assertTrue(login_successful)

    def test_non_admin_cannot_reset_password(self):
        """Test that non-admin users cannot reset passwords"""
        # Create test user to reset
        test_user = User.objects.create_user(
            username='resettest2',
            password='oldpassword',
            email='resettest2@test.com'
        )
        UserProfile.objects.create(user=test_user, role='student')
        
        # Login as student (non-admin)
        self.client.login(username='student', password='testpass123')
        
        # Try to access password reset page
        response = self.client.get(f'/users/{test_user.pk}/reset-password/')
        self.assertEqual(response.status_code, 403)  # Permission denied
        
        # Try to post to password reset
        response = self.client.post(f'/users/{test_user.pk}/reset-password/', {
            'new_password1': 'newpassword123',
            'new_password2': 'newpassword123'
        })
        self.assertEqual(response.status_code, 403)  # Permission denied

    def test_teacher_cannot_reset_password(self):
        """Test that teachers cannot reset passwords"""
        # Create test user to reset
        test_user = User.objects.create_user(
            username='resettest3',
            password='oldpassword',
            email='resettest3@test.com'
        )
        UserProfile.objects.create(user=test_user, role='student')
        
        # Login as teacher
        self.client.login(username='teacher', password='testpass123')
        
        # Try to access password reset page
        response = self.client.get(f'/users/{test_user.pk}/reset-password/')
        self.assertEqual(response.status_code, 403)  # Permission denied


class ExamAndFeeTestCase(TestCase):
    """Test exam and fee functionality"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(username='admin', password='test')
        self.profile = UserProfile.objects.create(user=self.user, role='admin')
        
        self.teacher = Teacher.objects.create(
            first_name='Test',
            last_name='Teacher',
            email='teacher@test.com',
            phone='1234567890',
            hire_date=date(2020, 1, 1),
            department='Mathematics'
        )
        
        self.course = Course.objects.create(
            title='Test Course',
            code=101,
            teacher=self.teacher
        )
        
        self.student = Student.objects.create(
            first_name='Test',
            last_name='Student',
            email='student@test.com',
            gender='M',  # Use correct choice value
            dob=date(2005, 1, 1),
            enrollment_date=date.today(),
            roll_no='TEST001'
        )
        
        self.exam = Exam.objects.create(
            name='Midterm Exam',
            Course=self.course,
            date=date.today() + timedelta(days=7)
        )
    
    def test_exam_creation(self):
        """Test exam model"""
        self.assertEqual(str(self.exam), 'Midterm Exam Test Course')
        self.assertEqual(self.exam.Course, self.course)
    
    def test_result_creation(self):
        """Test result model and calculations"""
        result = Result.objects.create(
            student=self.student,
            exam=self.exam,
            marks_obtained=85.0,
            total_marks=100.0,
            grade='A'
        )
        
        self.assertEqual(result.get_percentage(), 85.0)
        self.assertEqual(result.get_calculated_grade(), 'A')
        self.assertEqual(result.get_progress_color(), 'bg-success')
    
    def test_fee_creation(self):
        """Test fee model"""
        fee = Fee.objects.create(
            student=self.student,
            amount=Decimal('1000.00'),
            due_date=date.today() + timedelta(days=30),
            status='unpaid'
        )
        
        self.assertEqual(fee.student, self.student)
        self.assertEqual(fee.amount, Decimal('1000.00'))
        self.assertEqual(fee.status, 'unpaid')


class IntegrationTestCase(TestCase):
    """Integration tests for complete workflows"""
    
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='admin', password='testpass123'
        )
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            role='admin'
        )
    
    def test_complete_student_workflow(self):
        """Test complete student management workflow"""
        self.client.login(username='admin', password='testpass123')
        
        # Create guardian first
        guardian_data = {
            'first_name': 'John',
            'last_name': 'Doe',
            'relation': 'father',
            'phone': '1234567890',
            'email': 'john.doe@example.com',
            'address': '123 Main St'
        }
        guardian_response = self.client.post(reverse('guardian_add'), guardian_data)
        
        # Check if guardian was created successfully or if there were validation errors
        if guardian_response.status_code != 302:
            # Print form errors for debugging
            print("Guardian form errors:", guardian_response.context['form'].errors if 'form' in guardian_response.context else 'No form context')
        
        self.assertEqual(guardian_response.status_code, 302)  # Redirect after creation
        
        guardian = Guardian.objects.get(email='john.doe@example.com')
        
        # Create teacher
        teacher_data = {
            'first_name': 'Jane',
            'last_name': 'Smith',
            'email': 'jane.smith@example.com',
            'phone': '0987654321',
            'hire_date': '2020-01-01',
            'department': 'Mathematics'
        }
        teacher_response = self.client.post(reverse('teacher_add'), teacher_data)
        
        # Check if teacher was created successfully
        if teacher_response.status_code != 302:
            print("Teacher form errors:", teacher_response.context['form'].errors if 'form' in teacher_response.context else 'No form context')
        
        self.assertEqual(teacher_response.status_code, 302)
        
        teacher = Teacher.objects.get(email='jane.smith@example.com')
        
        # Create course
        course_data = {
            'title': 'Mathematics 101',
            'code': 102,  # Use unique code
            'description': 'Basic Mathematics',
            'teacher': teacher.id
        }
        course_response = self.client.post(reverse('course_add'), course_data)
        
        # Check if course was created successfully
        if course_response.status_code != 302:
            print("Course form errors:", course_response.context['form'].errors if 'form' in course_response.context else 'No form context')
        
        self.assertEqual(course_response.status_code, 302)
        
        course = Course.objects.get(code=102)
        
        # Create student
        student_data = {
            'first_name': 'Alice',
            'last_name': 'Johnson',
            'email': 'alice.johnson@example.com',
            'gender': 'F',  # Use the choice value from the model
            'dob': '2005-03-10',
            'enrollment_date': date.today().strftime('%Y-%m-%d'),
            'guardian': guardian.id,
            'roll_no': 'STU001',
            'phone': '5551234567',
            'address': '456 School Lane',
            'course': [course.id]
            # Note: p_image is optional in forms, we'll skip it for testing
        }
        student_response = self.client.post(reverse('student_add'), student_data)
        
        # Check if student was created successfully
        if student_response.status_code != 302:
            print("Student form errors:", student_response.context['form'].errors if 'form' in student_response.context else 'No form context')
        
        self.assertEqual(student_response.status_code, 302)
        
        # Verify student was created with course enrollment
        student = Student.objects.get(email='alice.johnson@example.com')
        self.assertEqual(student.course.count(), 1)
        self.assertEqual(student.course.first(), course)
    
    def test_permission_enforcement_integration(self):
        """Test that permissions are enforced across the system"""
        # Create a student user
        student_user = User.objects.create_user(
            username='student', password='testpass123'
        )
        student_profile = UserProfile.objects.create(
            user=student_user,
            role='student'
        )
        
        self.client.login(username='student', password='testpass123')
        
        # Test that student cannot access management functions
        forbidden_urls = [
            'student_add',
            'teacher_add', 
            'course_add'
        ]
        
        for url_name in forbidden_urls:
            response = self.client.get(reverse(url_name))
            self.assertEqual(
                response.status_code, 
                403, 
                f"Student should not be able to access {url_name}"
            )
