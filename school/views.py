import csv
from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views.generic.edit import CreateView, UpdateView, DeleteView
from django.db.models import Q, Sum, Count, Avg
from django.contrib.auth import logout, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils.decorators import method_decorator
from django.contrib import messages
from django.http import Http404, HttpResponseServerError
from django.core.paginator import Paginator
from django.db import models
from django.http import HttpResponse, Http404, JsonResponse
from django.urls import reverse_lazy, reverse
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import LoginView, LogoutView
from django.utils import timezone
from datetime import date, datetime, timedelta

# Model imports
from .models import (
    Teacher, Course, Student, Exam, Result, Fee, Guardian, 
    Attendance, Classroom
)

# Form imports
from .forms import (
    StudentForm, CourseForm, TeacherForm, ExamForm, ResultForm, 
    FeeForm, GuardianForm, CustomUserCreation
)

# ReportLab imports for PDF generation
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

# Other utility imports
import os
from django.conf import settings
from PIL import Image
import io
import json
from decimal import Decimal

# Import permission utilities
from .permission_utils import (
    StudentManagementMixin, TeacherManagementMixin, CourseManagementMixin,
    ExamManagementMixin, FeeManagementMixin, ReportViewMixin,
    require_permission, Permissions
)

# Custom mixin to redirect authenticated users away from auth pages
class AnonymousRequiredMixin:
    """
    Mixin that redirects authenticated users to home page.
    Use for login/signup views where logged-in users shouldn't access.
    """
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            messages.info(request, "You are already logged in!")
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

def home(request):
    # Get counts for dashboard
    total_students = Student.objects.count()
    total_teachers = Teacher.objects.count()
    total_courses = Course.objects.count()
    total_exams = Exam.objects.count()
    total_results = Result.objects.count()
    
    # Fee statistics
    total_fees_collected = Fee.objects.filter(status='paid').aggregate(
        total=models.Sum('amount'))['total'] or 0
    pending_fees = Fee.objects.filter(status='unpaid').count()
    
    # Recent exams
    recent_exams = Exam.objects.order_by('-date')[:5]
    
    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_courses': total_courses,
        'total_exams': total_exams,
        'total_results': total_results,
        'total_fees_collected': total_fees_collected,
        'pending_fees': pending_fees,
        'recent_exams': recent_exams,
    }
    
    return render(request, 'school/home.html', context)

class TeacherListView(ListView):
    model=Teacher
    template_name='school/teacher_list.html'
    context_object_name='teachers'


class CourseListView(ListView):
    model=Course
    template_name='school/course_list.html'
    context_object_name='courses'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        courses = context['courses']
        
        # Calculate courses with instructors
        courses_with_instructors = courses.filter(teacher__isnull=False).count()
        
        # Calculate total enrollments across all courses
        total_enrollments = sum(course.students.count() for course in courses)
        
        context['courses_with_instructors'] = courses_with_instructors
        context['total_enrollments'] = total_enrollments
        
        return context


class StudentListView(ListView):
    model=Student
    template_name='school/student_list.html'
    context_object_name='students'
    paginate_by=5

    def get_queryset(self):
        queryset= super().get_queryset()
        query=self.request.GET.get('q')
        if query:
            queryset=queryset.filter(
                Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(course__title__icontains=query)
            ).distinct()
        return queryset

    

class StudentDetailView(DetailView):
    model=Student
    template_name='school/student_detail.html'
    context_object_name='student'

class TeacherDetailView(DetailView):
    model=Teacher
    template_name='school/teacher_detail.html'
    context_object_name='teacher'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["courses"] = self.object.course_set.all() 
        return context
    

class CourseDetailView(DetailView):
    model=Course
    template_name='school/course_detail.html'
    context_object_name='course'

    def get_context_data(self, **kwargs):
        context= super().get_context_data(**kwargs)
        context['students']=Student.objects.filter(course=self.object)
        return context

class StudentCreateView(StudentManagementMixin, CreateView):
    model=Student
    form_class=StudentForm
    template_name='school/student_form.html'
    success_url='/students/'

class StudentUpdateView(StudentManagementMixin, UpdateView):
    model=Student
    form_class=StudentForm
    context_object_name='student'
    template_name='school/student_update_form.html'
    success_url='/students/'

class StudentDeleteView(StudentManagementMixin, DeleteView):
    model=Student
    context_object_name='student'
    success_url = reverse_lazy('student_list')

class TeacherCreateView(TeacherManagementMixin, CreateView):
    model=Teacher
    form_class=TeacherForm
    template_name='school/teacher_create.html'
    success_url='/teachers/'

class TeacherUpdateView(TeacherManagementMixin, UpdateView):
    model=Teacher
    form_class=TeacherForm
    template_name='school/teacher_update.html'
    success_url='/teachers/'

class CourseCreateView(CourseManagementMixin, CreateView):
    model=Course
    form_class=CourseForm
    success_url='/courses/'
    template_name='school/course_create.html'

class CourseUpdateView(CourseManagementMixin, UpdateView):
    model=Course
    form_class=CourseForm
    template_name='school/course_update.html'
    success_url='/courses/'

class CourseDeleteView(CourseManagementMixin, DeleteView):
    model=Course
    context_object_name='course'
    success_url = reverse_lazy('course_list')

class TeacherDeleteView(TeacherManagementMixin, DeleteView):
    model=Teacher
    context_object_name='teacher'
    success_url = reverse_lazy('teacher_list')


    def get_queryset(self):
        teacher_id=self.kwargs['pk']
        queryset= super().get_queryset()
        return queryset.filter(teacher__id=teacher_id)

class SignUpView(AnonymousRequiredMixin, CreateView):
    form_class=CustomUserCreation
    template_name='school/signup.html'
    success_url=reverse_lazy('login')
    
    def form_valid(self, form):
        messages.success(self.request, "Account created successfully! Please login.")
        return super().form_valid(form)
    
class CustomLoginView(AnonymousRequiredMixin, LoginView):
    template_name='school/login.html'
    authentication_form=AuthenticationForm

    def get_success_url(self):
        messages.success(self.request, f"Welcome back, {self.request.user.get_full_name() or self.request.user.username}!")
        return reverse_lazy('home')
        
    def form_invalid(self, form):
        messages.error(self.request, "Invalid username or password. Please try again.")
        return super().form_invalid(form)

def logout_view(request):
    logout(request)
    return redirect('/login/')  # Use absolute path

def guest_login(request):
    """Guest login functionality - creates a demo user for testing"""
    if request.user.is_authenticated:
        messages.info(request, "You are already logged in!")
        return redirect('home')
    
    # Get or create a guest user
    guest_username = "guest_user"
    guest_email = "guest@schoolmanagement.com"
    
    try:
        # Try to get existing guest user
        guest_user = User.objects.get(username=guest_username)
    except User.DoesNotExist:
        # Create new guest user if doesn't exist
        guest_user = User.objects.create_user(
            username=guest_username,
            email=guest_email,
            password="guest123",  # Simple password for demo
            first_name="Guest",
            last_name="User"
        )
        
        # Create user profile for guest if UserProfile model exists
        try:
            from .models import UserProfile
            UserProfile.objects.get_or_create(
                user=guest_user,
                defaults={
                    'role': 'student',  # Changed from 'staff' to 'student' for limited access
                    'status': 'active',
                    'can_view_reports': True,      # Can view reports
                    'can_manage_students': False,  # Cannot create/edit students
                    'can_manage_teachers': False,  # Cannot create/edit teachers
                    'can_manage_courses': False,   # Cannot create/edit courses
                    'can_manage_fees': False,      # Cannot manage fees
                    'can_manage_exams': False      # Cannot manage exams
                }
            )
        except Exception as e:
            # If UserProfile doesn't exist or error occurs, continue without it
            print(f"UserProfile creation skipped: {e}")
    
    # Login the guest user
    login(request, guest_user)
    
    # Update existing guest user permissions if needed
    try:
        from .models import UserProfile
        profile, created = UserProfile.objects.get_or_create(user=guest_user)
        if not created:  # If profile already exists, update permissions
            profile.role = 'student'
            profile.can_view_reports = True
            profile.can_manage_students = False
            profile.can_manage_teachers = False
            profile.can_manage_courses = False
            profile.can_manage_fees = False
            profile.can_manage_exams = False
            profile.save()
            print(f"Guest user permissions updated: {profile.can_manage_students}")
        else:
            print(f"New guest user profile created with role: {profile.role}")
    except Exception as e:
        print(f"Profile update skipped: {e}")
    
    messages.success(request, f"Welcome Guest User! You have read-only access to view school data.")
    return redirect('home')


@require_permission(Permissions.VIEW_REPORTS)
def student_report_pdf(request, pk):
    student = get_object_or_404(Student, pk=pk)
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="student_{student.first_name}_{student.last_name}_report.pdf"'
    
    p = canvas.Canvas(response, pagesize=A4)
    width, height = A4
    
    # Title and basic info
    p.setFont("Helvetica-Bold", 20)
    p.drawString(50, height - 50, f"Student Report: {student.first_name or ''} {student.last_name or ''}")
    
    # Student details - ALL FIELDS
    p.setFont("Helvetica", 12)
    y_position = height - 100
    
    # Basic Information
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y_position, "Personal Information:")
    y_position -= 25
    p.setFont("Helvetica", 12)
    
    p.drawString(50, y_position, f"First Name: {student.first_name or 'Not provided'}")
    y_position -= 20
    p.drawString(50, y_position, f"Last Name: {student.last_name or 'Not provided'}")
    y_position -= 20
    p.drawString(50, y_position, f"Roll Number: {student.roll_no or 'Not assigned'}")
    y_position -= 20
    p.drawString(50, y_position, f"Email: {student.email}")
    y_position -= 20
    p.drawString(50, y_position, f"Phone: {student.phone or 'Not provided'}")
    y_position -= 20
    p.drawString(50, y_position, f"Gender: {student.get_gender_display()}")
    y_position -= 20
    p.drawString(50, y_position, f"Date of Birth: {student.dob}")
    y_position -= 20
    p.drawString(50, y_position, f"Enrollment Date: {student.enrollment_date}")
    y_position -= 30
    
    # Address
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y_position, "Address:")
    y_position -= 20
    p.setFont("Helvetica", 12)
    # Handle long addresses by wrapping text
    address_text = student.address or 'Not provided'
    if len(address_text) > 80:
        # Split long addresses into multiple lines
        words = address_text.split()
        lines = []
        current_line = ""
        for word in words:
            if len(current_line + word) < 80:
                current_line += word + " "
            else:
                lines.append(current_line.strip())
                current_line = word + " "
        if current_line:
            lines.append(current_line.strip())
        
        for line in lines:
            p.drawString(50, y_position, line)
            y_position -= 15
    else:
        p.drawString(50, y_position, address_text)
        y_position -= 20
    
    y_position -= 10
    
    # Guardian Information
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y_position, "Guardian Information:")
    y_position -= 20
    p.setFont("Helvetica", 12)
    
    if student.guardian:
        p.drawString(50, y_position, f"Guardian Name: {student.guardian.first_name or ''} {student.guardian.last_name or ''}")
        y_position -= 20
        p.drawString(50, y_position, f"Relation: {student.guardian.get_relation_display() if student.guardian.relation else 'Not specified'}")
        y_position -= 20
        p.drawString(50, y_position, f"Guardian Phone: {student.guardian.phone}")
        y_position -= 20
        p.drawString(50, y_position, f"Guardian Email: {student.guardian.email or 'Not provided'}")
        y_position -= 20
    else:
        p.drawString(50, y_position, "No guardian information available")
        y_position -= 20
    
    y_position -= 10
    
    # OPTIMIZED IMAGE HANDLING - Display high quality image at top right
    if student.p_image:
        try:
            # Open and resize image before adding to PDF
            with Image.open(student.p_image.path) as img:
                # Use higher resolution thumbnail (increased from 150x180 to 200x240)
                img.thumbnail((200, 240), Image.LANCZOS)
                
                # Convert to RGB if needed
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Save to memory buffer with higher quality
                buffer = io.BytesIO()
                img.save(buffer, format='JPEG', quality=95, optimize=True, dpi=(300, 300))  # Higher quality settings
                buffer.seek(0)
                
                # Add to PDF with larger size for better visibility
                p.drawImage(ImageReader(buffer), 380, height - 220, width=140, height=180)
        except Exception:
            p.setFont("Helvetica", 10)
            p.drawString(400, height - 150, "Image not available")
    else:
        p.setFont("Helvetica", 10)
        p.drawString(400, height - 150, "No image")
    
    # Courses (optimized query)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(50, y_position, "Enrolled Courses:")
    y_position -= 25
    
    p.setFont("Helvetica", 12)
    # Use select_related to reduce database queries
    courses = student.course.select_related().all()
    if courses:
        for course in courses:
            p.drawString(70, y_position, f"• {course.title} ({course.code})")
            y_position -= 20
            if course.description:
                # Wrap long descriptions
                desc = course.description
                if len(desc) > 70:
                    desc = desc[:70] + "..."
                p.drawString(90, y_position, f"Description: {desc}")
                y_position -= 15
            if course.teacher:
                p.drawString(90, y_position, f"Teacher: {course.teacher.first_name} {course.teacher.last_name}")
                y_position -= 15
            y_position -= 5  # Extra spacing between courses
    else:
        p.drawString(70, y_position, "No courses enrolled")
    
    p.showPage()
    p.save()
    return response


@require_permission(Permissions.VIEW_REPORTS)
def export_students_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students.csv"'
    
    writer = csv.writer(response)
    
    # CSV Headers
    writer.writerow([
        'First Name', 
        'Last Name', 
        'Email', 
        'Gender', 
        'Date of Birth', 
        'Enrollment Date',
        'Courses'  # Changed from 'Course' to 'Courses'
    ])
    
    # Get all students with their courses
    students = Student.objects.prefetch_related('course').all()
    
    for student in students:
        # Get all course titles for this student
        course_titles = [course.title for course in student.course.all()]
        courses_string = ', '.join(course_titles) if course_titles else 'No courses'
        
        writer.writerow([
            student.first_name,
            student.last_name,
            student.email,
            student.get_gender_display(),
            student.dob,
            student.enrollment_date,
            courses_string  # All courses as comma-separated string
        ])
    
    return response

# Exam Views
class ExamListView(ListView):
    model = Exam
    template_name = 'school/exam_list.html'
    context_object_name = 'exams'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exams = context['exams']
        today = timezone.now().date()
        
        context['upcoming_exams_count'] = exams.filter(date__gte=today).count()
        context['completed_exams_count'] = exams.filter(date__lt=today).count()
        context['total_results'] = Result.objects.count()
        
        return context

class ExamCreateView(ExamManagementMixin, CreateView):
    model = Exam
    form_class = ExamForm
    template_name = 'school/exam_form.html'
    success_url = reverse_lazy('exam_list')

class ExamDetailView(DetailView):
    model = Exam
    template_name = 'school/exam_detail.html'
    context_object_name = 'exam'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['results'] = Result.objects.filter(exam=self.object).select_related('student')
        context['total_students'] = context['results'].count()
        if context['total_students'] > 0:
            context['average_marks'] = context['results'].aggregate(avg=Avg('marks_obtained'))['avg'] or 0
            context['highest_marks'] = context['results'].aggregate(max=models.Max('marks_obtained'))['max'] or 0
        return context

class ExamUpdateView(ExamManagementMixin, UpdateView):
    model = Exam
    form_class = ExamForm
    template_name = 'school/exam_form.html'
    success_url = reverse_lazy('exam_list')

# Fee Views
class FeeListView(ListView):
    model = Fee
    template_name = 'school/fee_list.html'
    context_object_name = 'fees'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fees = Fee.objects.all()
        
        context['total_collected'] = fees.filter(status='paid').aggregate(
            total=models.Sum('amount'))['total'] or 0
        context['total_pending'] = fees.filter(status='unpaid').aggregate(
            total=models.Sum('amount'))['total'] or 0
        context['overdue_count'] = fees.filter(
            status='unpaid', due_date__lt=timezone.now().date()).count()
        context['total_students_with_fees'] = fees.values('student').distinct().count()
        
        return context

# Result Views
class ResultListView(ListView):
    model = Result
    template_name = 'school/result_list.html'
    context_object_name = 'results'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        results = context['results']
        
        context['total_results'] = results.count()
        context['total_exams'] = Exam.objects.count()
        if results.exists():
            context['average_marks'] = results.aggregate(avg=Avg('marks_obtained'))['avg'] or 0
            context['highest_marks'] = results.aggregate(max=models.Max('marks_obtained'))['max'] or 0
        
        return context

class ResultCreateView(ExamManagementMixin, CreateView):
    model = Result
    form_class = ResultForm
    template_name = 'school/result_form.html'
    success_url = reverse_lazy('result_list')
    
    def get_initial(self):
        initial = super().get_initial()
        exam_pk = self.kwargs.get('exam_pk')
        if exam_pk:
            initial['exam'] = get_object_or_404(Exam, pk=exam_pk)
        return initial
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        exam_pk = self.kwargs.get('exam_pk')
        if exam_pk:
            kwargs['exam'] = get_object_or_404(Exam, pk=exam_pk)
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        exam_pk = self.kwargs.get('exam_pk')
        if exam_pk:
            exam = get_object_or_404(Exam, pk=exam_pk)
            context['exam'] = exam
            # Show enrolled students count
            context['enrolled_students_count'] = exam.Course.students.count()
        else:
            context['exam'] = None
            context['enrolled_students_count'] = 0
        return context
    
    def form_valid(self, form):
        try:
            messages.success(
                self.request, 
                f"Result for {form.cleaned_data['student'].full_name} "
                f"in {form.cleaned_data['exam'].name} has been successfully recorded."
            )
            return super().form_valid(form)
        except Exception as e:
            messages.error(self.request, f"Error saving result: {str(e)}")
            return self.form_invalid(form)

# Fee Views
class FeeListView(ListView):
    model = Fee
    template_name = 'school/fee_list.html'
    context_object_name = 'fees'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        fees = Fee.objects.all()
        
        context['total_collected'] = fees.filter(status='paid').aggregate(
            total=models.Sum('amount'))['total'] or 0
        context['total_pending'] = fees.filter(status='unpaid').aggregate(
            total=models.Sum('amount'))['total'] or 0
        context['overdue_count'] = fees.filter(
            status='unpaid', due_date__lt=timezone.now().date()).count()
        context['total_students_with_fees'] = fees.values('student').distinct().count()
        
        return context

class FeeCreateView(FeeManagementMixin, CreateView):
    model = Fee
    form_class = FeeForm
    template_name = 'school/fee_form.html'
    success_url = reverse_lazy('fee_list')

class FeeDetailView(DetailView):
    model = Fee
    template_name = 'school/fee_detail.html'
    context_object_name = 'fee'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['student'] = self.object.student
        context['is_overdue'] = (
            self.object.status == 'unpaid' and 
            self.object.due_date < timezone.now().date()
        )
        return context

class FeeUpdateView(FeeManagementMixin, UpdateView):
    model = Fee
    form_class = FeeForm
    template_name = 'school/fee_form.html'
    success_url = reverse_lazy('fee_list')

# Guardian Views
class GuardianListView(ListView):
    model = Guardian
    template_name = 'school/guardian_list.html'
    context_object_name = 'guardians'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get all guardians
        all_guardians = Guardian.objects.all()
        
        # Calculate statistics
        context['fathers_count'] = all_guardians.filter(relation='father').count()
        context['mothers_count'] = all_guardians.filter(relation='mother').count()
        context['other_guardians_count'] = all_guardians.filter(relation='guardian').count()
        
        return context

class GuardianCreateView(CreateView):
    model = Guardian
    form_class = GuardianForm
    template_name = 'school/guardian_form.html'
    success_url = reverse_lazy('guardian_list')

class GuardianDetailView(DetailView):
    model = Guardian
    template_name = 'school/guardian_detail.html'
    context_object_name = 'guardian'

class GuardianUpdateView(UpdateView):
    model = Guardian
    form_class = GuardianForm
    template_name = 'school/guardian_update.html'
    success_url = reverse_lazy('guardian_list')

class GuardianDeleteView(DeleteView):
    model = Guardian
    template_name = 'school/guardian_confirm_delete.html'
    success_url = reverse_lazy('guardian_list')

# Fee Mark as Paid View
@require_permission(Permissions.MANAGE_FEES)
def fee_mark_paid(request, pk):
    """Mark a fee as paid and set payment date to today"""
    fee = get_object_or_404(Fee, pk=pk)
    fee.status = 'paid'
    fee.payment_date = timezone.now().date()
    fee.save()
    messages.success(request, f'Fee for {fee.student.first_name} {fee.student.last_name} marked as paid successfully.')
    return redirect('fee_list')


def student_search_ajax(request):
    """AJAX view for searching students"""
    query = request.GET.get('q', '')
    course_id = request.GET.get('course_id', '')
    
    students = Student.objects.all()
    
    # Filter by search query
    if query:
        students = students.filter(
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query) |
            Q(roll_no__icontains=query)
        )
    
    # Get currently enrolled students for this course
    enrolled_students = []
    if course_id:
        try:
            course = Course.objects.get(pk=course_id)
            enrolled_students = list(course.students.values_list('id', flat=True))
        except Course.DoesNotExist:
            pass
    
    # Limit results to prevent overwhelming the UI
    students = students.order_by('first_name', 'last_name')[:20]
    
    results = []
    for student in students:
        label = f"{student.first_name} {student.last_name}"
        if student.email:
            label += f" ({student.email})"
        if student.roll_no:
            label += f" - Roll: {student.roll_no}"
            
        results.append({
            'id': student.id,
            'text': label,
            'selected': student.id in enrolled_students
        })
    
    return JsonResponse({'results': results})


def test_404_view(request):
    """Test view to trigger 404 error"""
    raise Http404("This is a test 404 error page")


def test_500_view(request):
    """Test view to trigger 500 error"""
    raise Exception("This is a test 500 error page")