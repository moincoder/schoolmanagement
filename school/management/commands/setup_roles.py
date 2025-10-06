from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from school.models import Permission, Role, UserProfile


class Command(BaseCommand):
    help = 'Setup initial roles and permissions for the school management system'

    def handle(self, *args, **options):
        self.stdout.write('Setting up roles and permissions...')
        
        # Create permissions
        permissions_data = [
            # Student Management
            ('view_student', 'View Students', 'Can view student information', 'students'),
            ('add_student', 'Add Student', 'Can add new students', 'students'),
            ('change_student', 'Edit Student', 'Can edit student information', 'students'),
            ('delete_student', 'Delete Student', 'Can delete students', 'students'),
            
            # Teacher Management
            ('view_teacher', 'View Teachers', 'Can view teacher information', 'teachers'),
            ('add_teacher', 'Add Teacher', 'Can add new teachers', 'teachers'),
            ('change_teacher', 'Edit Teacher', 'Can edit teacher information', 'teachers'),
            ('delete_teacher', 'Delete Teacher', 'Can delete teachers', 'teachers'),
            
            # Course Management
            ('view_course', 'View Courses', 'Can view course information', 'courses'),
            ('add_course', 'Add Course', 'Can add new courses', 'courses'),
            ('change_course', 'Edit Course', 'Can edit course information', 'courses'),
            ('delete_course', 'Delete Course', 'Can delete courses', 'courses'),
            
            # Exam Management
            ('view_exam', 'View Exams', 'Can view exam information', 'exams'),
            ('add_exam', 'Add Exam', 'Can add new exams', 'exams'),
            ('change_exam', 'Edit Exam', 'Can edit exam information', 'exams'),
            ('delete_exam', 'Delete Exam', 'Can delete exams', 'exams'),
            ('grade_exam', 'Grade Exams', 'Can grade and manage exam results', 'exams'),
            
            # Fee Management
            ('view_fee', 'View Fees', 'Can view fee information', 'fees'),
            ('add_fee', 'Add Fee', 'Can add new fees', 'fees'),
            ('change_fee', 'Edit Fee', 'Can edit fee information', 'fees'),
            ('delete_fee', 'Delete Fee', 'Can delete fees', 'fees'),
            ('collect_fee', 'Collect Fees', 'Can mark fees as paid', 'fees'),
            
            # Reports
            ('view_reports', 'View Reports', 'Can view system reports', 'reports'),
            ('export_data', 'Export Data', 'Can export data to CSV/PDF', 'reports'),
            
            # User Management
            ('view_user', 'View Users', 'Can view user accounts', 'users'),
            ('add_user', 'Add User', 'Can create new user accounts', 'users'),
            ('change_user', 'Edit User', 'Can edit user accounts', 'users'),
            ('delete_user', 'Delete User', 'Can delete user accounts', 'users'),
            ('assign_roles', 'Assign Roles', 'Can assign roles to users', 'users'),
        ]
        
        for codename, name, description, module in permissions_data:
            permission, created = Permission.objects.get_or_create(
                codename=codename,
                defaults={
                    'name': name,
                    'description': description,
                    'module': module
                }
            )
            if created:
                self.stdout.write(f'Created permission: {name}')
        
        # Create roles with permissions
        roles_data = [
            ('Administrator', 'Full system access', [
                'view_student', 'add_student', 'change_student', 'delete_student',
                'view_teacher', 'add_teacher', 'change_teacher', 'delete_teacher',
                'view_course', 'add_course', 'change_course', 'delete_course',
                'view_exam', 'add_exam', 'change_exam', 'delete_exam', 'grade_exam',
                'view_fee', 'add_fee', 'change_fee', 'delete_fee', 'collect_fee',
                'view_reports', 'export_data',
                'view_user', 'add_user', 'change_user', 'delete_user', 'assign_roles'
            ]),
            ('Teacher', 'Teaching and grading access', [
                'view_student', 'view_course', 'view_exam', 'add_exam', 'change_exam', 
                'grade_exam', 'view_reports'
            ]),
            ('Principal', 'Administrative oversight', [
                'view_student', 'add_student', 'change_student',
                'view_teacher', 'add_teacher', 'change_teacher',
                'view_course', 'add_course', 'change_course',
                'view_exam', 'view_fee', 'view_reports', 'export_data'
            ]),
            ('Accountant', 'Financial management', [
                'view_student', 'view_fee', 'add_fee', 'change_fee', 'collect_fee',
                'view_reports', 'export_data'
            ]),
            ('Staff', 'Basic administrative tasks', [
                'view_student', 'view_teacher', 'view_course'
            ]),
            ('Parent/Guardian', 'Child information access', [
                'view_student', 'view_exam', 'view_fee'
            ]),
            ('Student', 'Self information access', [
                'view_student', 'view_exam', 'view_fee'
            ])
        ]
        
        for role_name, description, permission_codes in roles_data:
            role, created = Role.objects.get_or_create(
                name=role_name,
                defaults={'description': description}
            )
            
            if created:
                self.stdout.write(f'Created role: {role_name}')
                
                # Add permissions to role
                for code in permission_codes:
                    try:
                        permission = Permission.objects.get(codename=code)
                        role.permissions.add(permission)
                    except Permission.DoesNotExist:
                        self.stdout.write(f'Permission {code} not found')
        
        # Create admin user if doesn't exist
        if not User.objects.filter(username='admin').exists():
            admin_user = User.objects.create_superuser(
                username='admin',
                email='admin@school.com',
                password='admin123',
                first_name='System',
                last_name='Administrator'
            )
            
            # Create user profile
            profile = UserProfile.objects.create(
                user=admin_user,
                role='admin',
                status='active',
                phone='123-456-7890',
                employee_id='EMP001'
            )
            
            self.stdout.write('Created admin user (username: admin, password: admin123)')
        
        self.stdout.write(self.style.SUCCESS('Successfully setup roles and permissions!'))