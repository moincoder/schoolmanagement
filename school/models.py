from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

# Create your models here.

class UserProfile(models.Model):
    """Extended user profile with role-based access"""
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('teacher', 'Teacher'),
        ('student', 'Student'),
        ('parent', 'Parent/Guardian'),
        ('staff', 'Staff Member'),
        ('principal', 'Principal'),
        ('librarian', 'Librarian'),
        ('accountant', 'Accountant'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
        ('pending', 'Pending Approval'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    phone = models.CharField(max_length=15, null=True, blank=True)
    address = models.TextField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_image = models.ImageField(upload_to='profiles/', null=True, blank=True)
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    hire_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Permission settings
    can_manage_students = models.BooleanField(default=False)
    can_manage_teachers = models.BooleanField(default=False)
    can_manage_courses = models.BooleanField(default=False)
    can_view_reports = models.BooleanField(default=False)
    can_manage_fees = models.BooleanField(default=False)
    can_manage_exams = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_role_display()})"
    
    def save(self, *args, **kwargs):
        # Auto-assign permissions based on role
        if self.role == 'admin':
            self.can_manage_students = True
            self.can_manage_teachers = True
            self.can_manage_courses = True
            self.can_view_reports = True
            self.can_manage_fees = True
            self.can_manage_exams = True
        elif self.role == 'teacher':
            self.can_view_reports = True
            self.can_manage_exams = True
        elif self.role == 'accountant':
            self.can_manage_fees = True
            self.can_view_reports = True
        elif self.role == 'principal':
            self.can_manage_students = True
            self.can_manage_teachers = True
            self.can_view_reports = True
            
        super().save(*args, **kwargs)
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_teacher(self):
        return self.role == 'teacher'
    
    @property
    def is_student(self):
        return self.role == 'student'
    
    @property
    def is_parent(self):
        return self.role == 'parent'


class Permission(models.Model):
    """Custom permissions for fine-grained access control"""
    name = models.CharField(max_length=100, unique=True)
    codename = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    module = models.CharField(max_length=50)  # students, teachers, courses, etc.
    
    def __str__(self):
        return self.name


class Role(models.Model):
    """Custom roles with specific permissions"""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField(Permission, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name


class UserRole(models.Model):
    """Link users to custom roles"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)
    assigned_date = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_roles')
    
    class Meta:
        unique_together = ('user', 'role')
    
    def __str__(self):
        return f"{self.user.username} - {self.role.name}"
class Teacher(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='teacher_profile')
    first_name=models.CharField(max_length=50, null=True)
    last_name=models.CharField(max_length=50,null=True)
    email=models.EmailField( max_length=254,unique=True)
    phone=models.CharField(max_length=15,null=True)
    hire_date=models.DateField(null=True)
    department=models.CharField(max_length=100)
    courses=models.ManyToManyField('Course',related_name='teachers',blank=True)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

class Course(models.Model):
    title=models.CharField( max_length=100)
    code=models.IntegerField(unique=True)
    description=models.TextField(blank=True,null=True)
    teacher=models.ForeignKey(Teacher,on_delete=models.SET_NULL,null=True)
    def __str__(self):
        return self.title

class Student(models.Model):
    g={
        'M':'Male',
        'F':'Female'
    }
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='student_profile')
    first_name=models.CharField(max_length=50,blank=True,null=True,default=None)
    last_name=models.CharField(max_length=50)
    roll_no=models.CharField(unique=True,default=None,null=False)
    phone=models.CharField(max_length=15,null=True)
    email=models.EmailField( max_length=254,unique=True)
    gender=models.CharField(choices=g, max_length=50)
    dob=models.DateField()
    p_image=models.ImageField(upload_to='students/', blank=True, null=True)
    enrollment_date=models.DateField(auto_now_add=True)
    course=models.ManyToManyField(Course, related_name='students', blank=True)
    address=models.TextField(default=None,null=True)
    guardian=models.ForeignKey('Guardian',on_delete=models.SET_NULL, null=True,blank=True)
    
    def __str__(self):
        return self.first_name + ' ' + self.last_name
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    


class Classroom(models.Model):
    name=models.CharField(null=False,max_length=50)
    capacity=models.IntegerField()
    grade=models.CharField(max_length=10)
    teacher=models.ForeignKey('Teacher',on_delete=models.SET_NULL, null=True,blank=True)

    def __str__(self):
        return self.name


class Attendance(models.Model):
    student=models.ForeignKey('Student',on_delete=models.CASCADE)
    course=models.ForeignKey('Course',on_delete=models.CASCADE)
    date=models.DateField()
    status=models.CharField(max_length=10,choices=[('present','Present'),('absent','Absent')])

    def __str__(self):
        return self.student.first_name +' '+ self.date


class Exam(models.Model):
    name=models.CharField(max_length=50)
    Course=models.ForeignKey('Course',on_delete=models.CASCADE)
    date=models.DateField()

    def __str__(self):
        return self.name +' '+ self.Course.title
    

class Result(models.Model):
    student=models.ForeignKey('Student',on_delete=models.CASCADE)
    exam=models.ForeignKey('Exam',on_delete=models.CASCADE)
    marks_obtained=models.FloatField()
    total_marks=models.FloatField()
    grade=models.CharField(max_length=20,null=True,blank=True,default=None,choices=[('A','A'),('A+','A+'),('B','B'),('B+','B+'),('C','C'),('D','D'),('F','F')])

    class Meta:
        unique_together = ('student', 'exam')
        verbose_name = 'Exam Result'
        verbose_name_plural = 'Exam Results'

    def clean(self):
        """Model-level validation"""
        # Validate student enrollment in exam's course
        if self.student and self.exam:
            if not self.exam.Course.students.filter(id=self.student.id).exists():
                from django.core.exceptions import ValidationError
                raise ValidationError(
                    f"Student '{self.student.full_name}' is not enrolled in course '{self.exam.Course.title}'"
                )
        
        # Validate marks
        if self.marks_obtained > self.total_marks:
            from django.core.exceptions import ValidationError
            raise ValidationError("Marks obtained cannot be greater than total marks")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def get_percentage(self):
        """Calculate percentage from marks obtained and total marks"""
        if self.total_marks and self.total_marks > 0:
            return round((self.marks_obtained / self.total_marks) * 100, 1)
        return 0

    def get_calculated_grade(self):
        """Calculate grade based on percentage"""
        percentage = self.get_percentage()
        if percentage >= 90:
            return 'A+'
        elif percentage >= 80:
            return 'A'
        elif percentage >= 70:
            return 'B+'
        elif percentage >= 60:
            return 'B'
        elif percentage >= 50:
            return 'C'
        else:
            return 'F'

    def get_progress_color(self):
        """Get progress bar color based on percentage"""
        percentage = self.get_percentage()
        if percentage >= 80:
            return 'bg-success'
        elif percentage >= 60:
            return 'bg-warning'
        else:
            return 'bg-danger'

    def __str__(self):
        return self.student.first_name + ' ' + self.exam.Course.title + ' ' + self.exam.name + ' Result'


class Fee(models.Model):
    student=models.ForeignKey('Student',on_delete=models.CASCADE)
    amount=models.DecimalField(max_digits=10,decimal_places=2)
    due_date=models.DateField()
    status=models.CharField(max_length=20,choices=[('paid','Paid'),('unpaid','Unpaid')])
    payment_date=models.DateField(null=True,blank=True)

    def month_calc(self, num):
        choice=[
            [1,'January'],
            [2,'February'],
            [3,'March'],
            [4,'April'],
            [5,'May'],
            [6,'June'],
            [7,'July'],
            [8,'August'],
            [9,'September'],
            [10,'October'],
            [11,'November'],
            [12,'December'],
        ]
        for i in choice:
            if i[0]==num:
                return i[1]
            
    def __str__(self):
        return self.student.first_name +' '+ self.month_calc(self.due_date.month) +' Fee'


class Guardian(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='guardian_profile')
    first_name=models.CharField(max_length=50,null=True,blank=True,default=None)
    last_name=models.CharField(max_length=50,null=True,blank=True,default=None)
    relation=models.CharField(max_length=20,null=True,blank=True,default=None,choices=[('father','Father'),('mother','Mother'),('guardian','Guardian')])
    phone=models.CharField(max_length=20)
    email=models.EmailField(max_length=50,unique=True,null=True,blank=True)
    address=models.TextField()

    def __str__(self):
        return self.first_name + ' ' + self.last_name
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"



