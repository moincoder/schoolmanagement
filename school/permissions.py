from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from .models import Permission, Role, UserRole, UserProfile


def role_required(roles):
    """
    Decorator that requires user to have one of the specified roles
    Usage: @role_required(['admin', 'teacher'])
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if not hasattr(request.user, 'profile'):
                raise PermissionDenied("User profile not found")
            
            user_role = request.user.profile.role
            if user_role not in roles:
                raise PermissionDenied(f"This action requires one of these roles: {', '.join(roles)}")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def permission_required(permission_codename):
    """
    Decorator that requires user to have specific permission
    Usage: @permission_required('add_student')
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if has_permission(request.user, permission_codename):
                return view_func(request, *args, **kwargs)
            else:
                raise PermissionDenied(f"Permission required: {permission_codename}")
        return _wrapped_view
    return decorator


def has_permission(user, permission_codename):
    """Check if user has specific permission"""
    if user.is_superuser:
        return True
    
    try:
        profile = user.profile
        
        # Check built-in permissions based on role
        if profile.role == 'admin':
            return True
        
        # Check custom role permissions
        user_roles = UserRole.objects.filter(user=user, role__is_active=True)
        for user_role in user_roles:
            if user_role.role.permissions.filter(codename=permission_codename).exists():
                return True
        
        return False
    except:
        return False


def can_manage_students(user):
    """Check if user can manage students"""
    return has_permission(user, 'add_student') or getattr(user.profile, 'can_manage_students', False)


def can_manage_teachers(user):
    """Check if user can manage teachers"""
    return has_permission(user, 'add_teacher') or getattr(user.profile, 'can_manage_teachers', False)


def can_manage_courses(user):
    """Check if user can manage courses"""
    return has_permission(user, 'add_course') or getattr(user.profile, 'can_manage_courses', False)


def can_view_reports(user):
    """Check if user can view reports"""
    return has_permission(user, 'view_reports') or getattr(user.profile, 'can_view_reports', False)


class RoleRequiredMixin(LoginRequiredMixin):
    """Mixin that requires user to have specific role"""
    required_roles = []
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not hasattr(request.user, 'profile'):
            raise PermissionDenied("User profile not found")
        
        user_role = request.user.profile.role
        if user_role not in self.required_roles and not request.user.is_superuser:
            raise PermissionDenied(f"This page requires one of these roles: {', '.join(self.required_roles)}")
        
        return super().dispatch(request, *args, **kwargs)


class PermissionRequiredMixin(LoginRequiredMixin):
    """Mixin that requires user to have specific permission"""
    required_permission = None
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not has_permission(request.user, self.required_permission):
            raise PermissionDenied(f"Permission required: {self.required_permission}")
        
        return super().dispatch(request, *args, **kwargs)


class AdminRequiredMixin(RoleRequiredMixin):
    """Mixin that requires admin role"""
    required_roles = ['admin']


class TeacherRequiredMixin(RoleRequiredMixin):
    """Mixin that requires teacher or admin role"""
    required_roles = ['teacher', 'admin', 'principal']


class StaffRequiredMixin(RoleRequiredMixin):
    """Mixin that requires staff, admin, or teacher role"""
    required_roles = ['staff', 'admin', 'teacher', 'principal']