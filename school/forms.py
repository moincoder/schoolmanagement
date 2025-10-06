
from django import forms
from .models import Course, Student, Teacher, Exam, Result, Fee, Guardian
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone




class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'email', 'gender', 'dob', 'p_image', 'course', 'roll_no', 'phone', 'address', 'guardian']
        widgets = {
            'dob': forms.SelectDateWidget(years=range(1980, 2025)),
            'address': forms.Textarea(attrs={'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make these fields optional for form validation
        self.fields['p_image'].required = False
        self.fields['phone'].required = False
        self.fields['address'].required = False
        
    def clean_email(self):
        email = self.cleaned_data['email']
        # Check if email exists for other students (exclude current instance if editing)
        existing_students = Student.objects.filter(email=email)
        
        # If we're editing an existing student, exclude it from the check
        if self.instance.pk:
            existing_students = existing_students.exclude(pk=self.instance.pk)
        
        if existing_students.exists():
            raise forms.ValidationError('This Email is Already in use')
        return email
    
    def clean_roll_no(self):
        roll_no = self.cleaned_data['roll_no']
        # Check if roll number exists for other students (exclude current instance if editing)
        existing_students = Student.objects.filter(roll_no=roll_no)
        
        # If we're editing an existing student, exclude it from the check
        if self.instance.pk:
            existing_students = existing_students.exclude(pk=self.instance.pk)
        
        if existing_students.exists():
            raise forms.ValidationError('This Roll Number is Already in use')
        return roll_no

class CourseForm(forms.ModelForm):
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.all(),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select student-multiselect',
            'multiple': True,
            'data-placeholder': 'Search and select students...',
            'style': 'height: 200px;'
        }),
        required=False,
        help_text="Hold Ctrl (Cmd on Mac) to select multiple students. Use the search box to find specific students."
    )

    class Meta:
        model = Course
        fields = ['title', 'code', 'teacher', 'students', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.NumberInput(attrs={'class': 'form-control'}),
            'teacher': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # If editing an existing course, pre-select the enrolled students
        if self.instance and self.instance.pk:
            self.fields['students'].initial = self.instance.students.all()
        
        # Optimize queryset and add better labels
        self.fields['students'].queryset = Student.objects.select_related().order_by('first_name', 'last_name')
        
        # Create better choice labels with additional info
        choices = []
        for student in self.fields['students'].queryset:
            label = f"{student.first_name} {student.last_name}"
            if student.email:
                label += f" ({student.email})"
            if student.roll_no:
                label += f" - Roll: {student.roll_no}"
            choices.append((student.pk, label))
        
        self.fields['students'].choices = choices

    def save(self, commit=True):
        course = super().save(commit)
        if commit:
            # Clear existing students and set the new ones
            course.students.clear()
            if self.cleaned_data.get('students'):
                course.students.set(self.cleaned_data['students'])
        return course


class TeacherForm(forms.ModelForm):
    courses = forms.ModelMultipleChoiceField(
        queryset=Course.objects.all(),
        widget=forms.CheckboxSelectMultiple(attrs={
            'class': 'course-checkbox-list'
        }),
        required=False,
        help_text="Select courses this teacher will teach"
    )
    
    class Meta:
        model = Teacher
        fields = ['first_name','last_name', 'email', 'department', 'phone', 'hire_date', 'courses']
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
            'department': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter department'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number'
            }),
            'hire_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set initial values for courses if editing
        if self.instance.pk:
            self.fields['courses'].initial = self.instance.courses.all()
    def clean_email(self):
        email = self.cleaned_data['email']
        # Check if email exists for other teachers (exclude current instance if editing)
        existing_teachers = Teacher.objects.filter(email=email)
        
        # If we're editing an existing teacher, exclude it from the check
        if self.instance.pk:
            existing_teachers = existing_teachers.exclude(pk=self.instance.pk)
        
        if existing_teachers.exists():
            raise forms.ValidationError('Teacher with this email already Exists.')
        return email


class ExamForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = ['name', 'Course', 'date']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter exam title (e.g., Mathematics Midterm Exam)',
                'required': True
            }),
            'Course': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'date': forms.DateInput(attrs={
                'type': 'date', 
                'class': 'form-control',
                'required': True
            }),
        }
        labels = {
            'name': 'Exam Title',
            'Course': 'Course/Subject',
            'date': 'Exam Date',
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['Course'].queryset = Course.objects.all()
        self.fields['Course'].empty_label = "Select a course"
        
        # Set minimum date to today
        from django.utils import timezone
        today = timezone.now().date()
        self.fields['date'].widget.attrs['min'] = today.isoformat()


class ResultForm(forms.ModelForm):
    class Meta:
        model = Result
        fields = ['student', 'exam', 'marks_obtained', 'total_marks', 'grade']
        widgets = {
            'student': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'exam': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'marks_obtained': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01', 
                'min': '0',
                'placeholder': 'Enter obtained marks',
                'required': True
            }),
            'total_marks': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01', 
                'min': '0',
                'placeholder': 'Enter total marks',
                'required': True
            }),
            'grade': forms.Select(attrs={
                'class': 'form-select'
            }),
        }
        labels = {
            'student': 'Student',
            'exam': 'Exam',
            'marks_obtained': 'Marks Obtained',
            'total_marks': 'Total Marks',
            'grade': 'Grade'
        }
    
    def __init__(self, *args, **kwargs):
        exam = kwargs.pop('exam', None)
        super().__init__(*args, **kwargs)
        
        if exam:
            self.fields['exam'].initial = exam
            self.fields['exam'].widget = forms.HiddenInput()
            # Filter students enrolled in the exam's course ONLY
            self.fields['student'].queryset = exam.Course.students.all()
            self.exam = exam
        else:
            # If no exam is pre-selected, show all students and exams
            self.fields['student'].queryset = Student.objects.all()
            self.fields['exam'].queryset = Exam.objects.all()
        
        # Set empty labels
        self.fields['student'].empty_label = "Select a student"
        if not exam:  # Only show empty label if exam is not pre-selected
            self.fields['exam'].empty_label = "Select an exam"
        self.fields['grade'].empty_label = "Select grade (optional)"
    
    def clean(self):
        cleaned_data = super().clean()
        student = cleaned_data.get('student')
        exam = cleaned_data.get('exam')
        marks_obtained = cleaned_data.get('marks_obtained')
        total_marks = cleaned_data.get('total_marks')
        
        # Validate student enrollment in exam's course
        if student and exam:
            if not exam.Course.students.filter(id=student.id).exists():
                raise forms.ValidationError(
                    f"Student '{student.full_name}' is not enrolled in course '{exam.Course.title}'. "
                    f"Please enroll the student in this course first before adding exam results."
                )
        
        # Validate marks
        if marks_obtained is not None and total_marks is not None:
            if marks_obtained > total_marks:
                raise forms.ValidationError(
                    "Marks obtained cannot be greater than total marks."
                )
            if marks_obtained < 0:
                raise forms.ValidationError(
                    "Marks obtained cannot be negative."
                )
            if total_marks <= 0:
                raise forms.ValidationError(
                    "Total marks must be greater than zero."
                )
        
        # Check for duplicate result
        if student and exam:
            # If this is an edit, exclude current instance
            existing_result = Result.objects.filter(student=student, exam=exam)
            if self.instance.pk:
                existing_result = existing_result.exclude(pk=self.instance.pk)
            
            if existing_result.exists():
                raise forms.ValidationError(
                    f"Result for student '{student.full_name}' in exam '{exam.name}' already exists. "
                    f"Please edit the existing result instead of creating a new one."
                )
        
        return cleaned_data
    
    def clean_student(self):
        """Additional validation for student field"""
        student = self.cleaned_data.get('student')
        exam = self.cleaned_data.get('exam') or getattr(self, 'exam', None)
        
        # If exam is pre-selected, ensure student is in filtered queryset
        if hasattr(self, 'exam') and self.exam and student:
            if not self.exam.Course.students.filter(id=student.id).exists():
                raise forms.ValidationError(
                    f"This student is not enrolled in {self.exam.Course.title}"
                )
        
        return student
        
    def clean(self):
        cleaned_data = super().clean()
        marks_obtained = cleaned_data.get('marks_obtained')
        total_marks = cleaned_data.get('total_marks')
        
        if marks_obtained and total_marks:
            if marks_obtained > total_marks:
                raise forms.ValidationError("Marks obtained cannot be greater than total marks.")
        
        return cleaned_data


class FeeForm(forms.ModelForm):
    class Meta:
        model = Fee
        fields = ['student', 'amount', 'due_date', 'status', 'payment_date']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'payment_date': forms.DateInput(attrs={'type': 'date'}),
            'amount': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['payment_date'].required = False
        
    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        payment_date = cleaned_data.get('payment_date')
        
        if status == 'paid' and not payment_date:
            cleaned_data['payment_date'] = timezone.now().date()
        elif status == 'unpaid':
            cleaned_data['payment_date'] = None
            
        return cleaned_data


class GuardianForm(forms.ModelForm):
    class Meta:
        model = Guardian
        fields = ['first_name', 'last_name', 'relation', 'phone', 'email', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:  # Only validate if email is provided (since it can be blank)
            # Check if email exists for other guardians (exclude current instance if editing)
            existing_guardians = Guardian.objects.filter(email=email)
            
            # If we're editing an existing guardian, exclude it from the check
            if self.instance.pk:
                existing_guardians = existing_guardians.exclude(pk=self.instance.pk)
            
            if existing_guardians.exists():
                raise forms.ValidationError('Guardian with this email already exists.')
        return email


class CustomUserCreation(UserCreationForm):
    email=forms.EmailField(required=True)

    class Meta():
        model=User
        fields=['first_name','last_name','email','username','password1','password2']