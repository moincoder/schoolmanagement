from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.db.models import Q
from django.http import JsonResponse, HttpResponseForbidden
from django.contrib.auth.forms import UserCreationForm, SetPasswordForm
from django import forms

from .models import UserProfile, Role, Permission, UserRole
from .permissions import permission_required, role_required


class UserProfileForm(forms.ModelForm):
    """Form for creating/editing user profiles"""
    class Meta:
        model = UserProfile
        fields = [
            'role', 'status', 'phone', 'address', 'date_of_birth', 
            'profile_image', 'employee_id', 'department', 'hire_date',
            'can_manage_students', 'can_manage_teachers', 'can_manage_courses',
            'can_view_reports', 'can_manage_fees', 'can_manage_exams'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'hire_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'employee_id': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
        }


class CreateUserForm(UserCreationForm):
    """Extended user creation form"""
    first_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=30, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))
    
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget = forms.PasswordInput(attrs={'class': 'form-control'})
        self.fields['password2'].widget = forms.PasswordInput(attrs={'class': 'form-control'})


class UserManagementListView(LoginRequiredMixin, ListView):
    """List all users with their roles and status"""
    model = User
    template_name = 'school/user_management/user_list.html'
    context_object_name = 'users'
    paginate_by = 20
    
    def dispatch(self, request, *args, **kwargs):
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        # Allow superusers and admin role users
        if request.user.is_superuser:
            return super().dispatch(request, *args, **kwargs)
        
        # Check if user has profile and admin role
        if hasattr(request.user, 'profile') and request.user.profile and request.user.profile.role == 'admin':
            return super().dispatch(request, *args, **kwargs)
        
        # If none of the above, deny access
        return admin_required_response(request, "You need administrator privileges to access user management.")
    
    def get_queryset(self):
        queryset = User.objects.select_related('profile').order_by('-date_joined')
        search = self.request.GET.get('search')
        role = self.request.GET.get('role')
        status = self.request.GET.get('status')
        
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )
        
        if role:
            queryset = queryset.filter(profile__role=role)
        
        if status:
            queryset = queryset.filter(profile__status=status)
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['roles'] = UserProfile.ROLE_CHOICES
        context['statuses'] = UserProfile.STATUS_CHOICES
        context['search'] = self.request.GET.get('search', '')
        context['selected_role'] = self.request.GET.get('role', '')
        context['selected_status'] = self.request.GET.get('status', '')
        return context


class UserDetailView(LoginRequiredMixin, DetailView):
    """View user details with profile information"""
    model = User
    template_name = 'school/user_management/user_detail.html'
    context_object_name = 'user_obj'
    
    def dispatch(self, request, *args, **kwargs):
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        # Allow superusers and admin role users
        if request.user.is_superuser:
            return super().dispatch(request, *args, **kwargs)
        
        # Check if user has profile and admin role
        if hasattr(request.user, 'profile') and request.user.profile and request.user.profile.role == 'admin':
            return super().dispatch(request, *args, **kwargs)
        
        # If none of the above, deny access
        return admin_required_response(request, "You need administrator privileges to view user details.")
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.object
        context['user_roles'] = UserRole.objects.filter(user=user).select_related('role')
        context['available_roles'] = Role.objects.filter(is_active=True)
        return context


def check_admin_access(user):
    """Helper function to check if user has admin access"""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if hasattr(user, 'profile') and user.profile and user.profile.role == 'admin':
        return True
    return False


def admin_required_response(request, message="You need administrator privileges to access this page."):
    """Return custom 403 page for admin-required views"""
    return HttpResponseForbidden(render(request, '403.html', {
        'title': 'Access Denied - Administrator Required',
        'message': message,
        'user': request.user
    }))


@login_required
def create_user_view(request):
    """Create new user with profile"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can create new users.")
        
    if request.method == 'POST':
        user_form = CreateUserForm(request.POST)
        profile_form = UserProfileForm(request.POST, request.FILES)
        
        if user_form.is_valid() and profile_form.is_valid():
            # Create user
            user = user_form.save()
            
            # Create profile
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.save()
            
            messages.success(request, f'User {user.username} created successfully!')
            return redirect('user_list')
    else:
        user_form = CreateUserForm()
        profile_form = UserProfileForm()
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'title': 'Create New User'
    }
    return render(request, 'school/user_management/user_form.html', context)


@login_required
def edit_user_view(request, pk):
    """Edit user and profile information"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can edit user information.")
        
    user = get_object_or_404(User, pk=pk)
    profile, created = UserProfile.objects.get_or_create(user=user)
    
    class UserEditForm(forms.ModelForm):
        class Meta:
            model = User
            fields = ['first_name', 'last_name', 'email', 'is_active']
            widgets = {
                'first_name': forms.TextInput(attrs={'class': 'form-control'}),
                'last_name': forms.TextInput(attrs={'class': 'form-control'}),
                'email': forms.EmailInput(attrs={'class': 'form-control'}),
                'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'})
            }
    
    if request.method == 'POST':
        user_form = UserEditForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, request.FILES, instance=profile)
        
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, f'User {user.username} updated successfully!')
            return redirect('user_detail', pk=user.pk)
    else:
        user_form = UserEditForm(instance=user)
        profile_form = UserProfileForm(instance=profile)
    
    context = {
        'user_form': user_form,
        'profile_form': profile_form,
        'user_obj': user,
        'title': f'Edit User: {user.username}'
    }
    return render(request, 'school/user_management/user_form.html', context)


@login_required
def assign_role_view(request, user_pk, role_pk):
    """Assign role to user"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can assign roles to users.")
        
    user = get_object_or_404(User, pk=user_pk)
    role = get_object_or_404(Role, pk=role_pk)
    
    user_role, created = UserRole.objects.get_or_create(
        user=user,
        role=role,
        defaults={'assigned_by': request.user}
    )
    
    if created:
        messages.success(request, f'Role "{role.name}" assigned to {user.username}')
    else:
        messages.info(request, f'User {user.username} already has role "{role.name}"')
    
    return redirect('user_detail', pk=user_pk)


@login_required
def remove_role_view(request, user_pk, role_pk):
    """Remove role from user"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can remove roles from users.")
        
    user = get_object_or_404(User, pk=user_pk)
    role = get_object_or_404(Role, pk=role_pk)
    
    try:
        user_role = UserRole.objects.get(user=user, role=role)
        user_role.delete()
        messages.success(request, f'Role "{role.name}" removed from {user.username}')
    except UserRole.DoesNotExist:
        messages.error(request, f'User {user.username} does not have role "{role.name}"')
    
    return redirect('user_detail', pk=user_pk)


class RoleListView(LoginRequiredMixin, ListView):
    """List all roles with permissions"""
    model = Role
    template_name = 'school/user_management/role_list.html'
    context_object_name = 'roles'
    
    def dispatch(self, request, *args, **kwargs):
        # Check if user is authenticated
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        # Allow superusers and admin role users
        if request.user.is_superuser:
            return super().dispatch(request, *args, **kwargs)
        
        # Check if user has profile and admin role
        if hasattr(request.user, 'profile') and request.user.profile and request.user.profile.role == 'admin':
            return super().dispatch(request, *args, **kwargs)
        
        # If none of the above, deny access
        return admin_required_response(request, "You need administrator privileges to view roles.")


@login_required
def reset_user_password_view(request, pk):
    """Reset user password (Admin only)"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can reset user passwords.")
        
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        form = SetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f'Password for {user.username} has been reset successfully!')
            return redirect('user_detail', pk=user.pk)
    else:
        form = SetPasswordForm(user)
    
    context = {
        'form': form,
        'user_obj': user,
        'title': f'Reset Password for: {user.username}'
    }
    return render(request, 'school/user_management/reset_password.html', context)


@login_required
def toggle_user_status(request, pk):
    """Toggle user active status via AJAX"""
    if not check_admin_access(request.user):
        return admin_required_response(request, "Only administrators can toggle user status.")
        
    if request.method == 'POST':
        user = get_object_or_404(User, pk=pk)
        user.is_active = not user.is_active
        user.save()
        
        # Also update profile status
        if hasattr(user, 'profile'):
            if user.is_active:
                user.profile.status = 'active'
            else:
                user.profile.status = 'inactive'
            user.profile.save()
        
        return JsonResponse({
            'success': True,
            'is_active': user.is_active,
            'status': 'Active' if user.is_active else 'Inactive'
        })
    
    return JsonResponse({'success': False})