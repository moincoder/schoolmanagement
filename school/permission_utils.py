"""
Permission utilities for role-based access control in school management system.
This module provides decorators, mixins, and utility functions for enforcing 
permissions based on UserProfile settings.
"""

from functools import wraps
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.http import HttpResponseForbidden
from django.contrib import messages


def permission_denied_response(request, message="You don't have permission to access this page."):
    """Return custom 403 page for permission-denied views"""
    return HttpResponseForbidden(render(request, '403.html', {
        'title': 'Access Denied - Permission Required',
        'message': message,
        'user': request.user
    }))


def check_user_permission(user, permission_name):
    """
    Check if user has a specific permission.
    
    Args:
        user: Django User object
        permission_name: String permission name (e.g., 'can_manage_students')
    
    Returns:
        bool: True if user has permission, False otherwise
    """
    if not user.is_authenticated:
        return False
    
    # Superusers have all permissions
    if user.is_superuser:
        return True
    
    # Check if user has profile
    if not hasattr(user, 'profile') or not user.profile:
        return False
    
    # Admin role has all permissions
    if user.profile.role == 'admin':
        return True
    
    # Check specific permission
    return getattr(user.profile, permission_name, False)


def check_multiple_permissions(user, permission_names, require_all=False):
    """
    Check if user has multiple permissions.
    
    Args:
        user: Django User object
        permission_names: List of permission names
        require_all: If True, user must have ALL permissions. If False, user needs ANY permission.
    
    Returns:
        bool: True if permission check passes, False otherwise
    """
    if require_all:
        return all(check_user_permission(user, perm) for perm in permission_names)
    else:
        return any(check_user_permission(user, perm) for perm in permission_names)


def require_permission(permission_name, raise_exception=True):
    """
    Decorator for function-based views that requires a specific permission.
    
    Args:
        permission_name: String permission name (e.g., 'can_manage_students')
        raise_exception: If True, raises PermissionDenied. If False, redirects with message.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if check_user_permission(request.user, permission_name):
                return view_func(request, *args, **kwargs)
            else:
                if raise_exception:
                    raise PermissionDenied(f"Access denied. '{permission_name}' permission required.")
                else:
                    messages.error(request, f"Access denied. You don't have permission to perform this action.")
                    return redirect('home')
        return _wrapped_view
    return decorator


def require_any_permission(*permission_names, raise_exception=True):
    """
    Decorator that requires ANY of the specified permissions.
    
    Args:
        permission_names: Variable number of permission names
        raise_exception: If True, raises PermissionDenied. If False, redirects with message.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if check_multiple_permissions(request.user, permission_names, require_all=False):
                return view_func(request, *args, **kwargs)
            else:
                if raise_exception:
                    raise PermissionDenied(f"Access denied. One of these permissions required: {', '.join(permission_names)}")
                else:
                    messages.error(request, f"Access denied. You don't have permission to perform this action.")
                    return redirect('home')
        return _wrapped_view
    return decorator


def require_all_permissions(*permission_names, raise_exception=True):
    """
    Decorator that requires ALL of the specified permissions.
    
    Args:
        permission_names: Variable number of permission names
        raise_exception: If True, raises PermissionDenied. If False, redirects with message.
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if check_multiple_permissions(request.user, permission_names, require_all=True):
                return view_func(request, *args, **kwargs)
            else:
                if raise_exception:
                    raise PermissionDenied(f"Access denied. All these permissions required: {', '.join(permission_names)}")
                else:
                    messages.error(request, f"Access denied. You don't have permission to perform this action.")
                    return redirect('home')
        return _wrapped_view
    return decorator


class PermissionRequiredMixin(LoginRequiredMixin):
    """
    Mixin for class-based views that requires a specific permission.
    
    Usage:
        class MyView(PermissionRequiredMixin, CreateView):
            permission_name = 'can_manage_students'
            # ... rest of view
    """
    permission_name = None
    raise_exception = True
    
    def dispatch(self, request, *args, **kwargs):
        if not self.permission_name:
            raise ValueError("PermissionRequiredMixin requires 'permission_name' to be set")
        
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not check_user_permission(request.user, self.permission_name):
            if self.raise_exception:
                raise PermissionDenied(f"Access denied. '{self.permission_name}' permission required.")
            else:
                messages.error(request, "Access denied. You don't have permission to perform this action.")
                return redirect('home')
        
        return super().dispatch(request, *args, **kwargs)


class AnyPermissionRequiredMixin(LoginRequiredMixin):
    """
    Mixin for class-based views that requires ANY of the specified permissions.
    
    Usage:
        class MyView(AnyPermissionRequiredMixin, CreateView):
            permission_names = ['can_manage_students', 'can_manage_teachers']
            # ... rest of view
    """
    permission_names = None
    raise_exception = True
    
    def dispatch(self, request, *args, **kwargs):
        if not self.permission_names:
            raise ValueError("AnyPermissionRequiredMixin requires 'permission_names' to be set")
        
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not check_multiple_permissions(request.user, self.permission_names, require_all=False):
            if self.raise_exception:
                raise PermissionDenied(f"Access denied. One of these permissions required: {', '.join(self.permission_names)}")
            else:
                messages.error(request, "Access denied. You don't have permission to perform this action.")
                return redirect('home')
        
        return super().dispatch(request, *args, **kwargs)


class AllPermissionsRequiredMixin(LoginRequiredMixin):
    """
    Mixin for class-based views that requires ALL of the specified permissions.
    
    Usage:
        class MyView(AllPermissionsRequiredMixin, CreateView):
            permission_names = ['can_manage_students', 'can_view_reports']
            # ... rest of view
    """
    permission_names = None
    raise_exception = True
    
    def dispatch(self, request, *args, **kwargs):
        if not self.permission_names:
            raise ValueError("AllPermissionsRequiredMixin requires 'permission_names' to be set")
        
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not check_multiple_permissions(request.user, self.permission_names, require_all=True):
            if self.raise_exception:
                raise PermissionDenied(f"Access denied. All these permissions required: {', '.join(self.permission_names)}")
            else:
                messages.error(request, "Access denied. You don't have permission to perform this action.")
                return redirect('home')
        
        return super().dispatch(request, *args, **kwargs)


# Convenience mixins for common permission combinations
class StudentManagementMixin(PermissionRequiredMixin):
    """Mixin for views that require student management permission"""
    permission_name = 'can_manage_students'


class TeacherManagementMixin(PermissionRequiredMixin):
    """Mixin for views that require teacher management permission"""
    permission_name = 'can_manage_teachers'


class CourseManagementMixin(PermissionRequiredMixin):
    """Mixin for views that require course management permission"""
    permission_name = 'can_manage_courses'


class ExamManagementMixin(PermissionRequiredMixin):
    """Mixin for views that require exam management permission"""
    permission_name = 'can_manage_exams'


class FeeManagementMixin(PermissionRequiredMixin):
    """Mixin for views that require fee management permission"""
    permission_name = 'can_manage_fees'


class ReportViewMixin(PermissionRequiredMixin):
    """Mixin for views that require report viewing permission"""
    permission_name = 'can_view_reports'


# Permission constants
class Permissions:
    """Constants for permission names to avoid typos"""
    MANAGE_STUDENTS = 'can_manage_students'
    MANAGE_TEACHERS = 'can_manage_teachers'
    MANAGE_COURSES = 'can_manage_courses'
    MANAGE_EXAMS = 'can_manage_exams'
    MANAGE_FEES = 'can_manage_fees'
    VIEW_REPORTS = 'can_view_reports'