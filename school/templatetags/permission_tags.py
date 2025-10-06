"""
Template tags for checking user permissions in templates.
"""

from django import template
from ..permission_utils import check_user_permission

register = template.Library()

@register.simple_tag
def user_has_permission(user, permission_name):
    """
    Template tag to check if user has a specific permission.
    
    Usage in template:
    {% load permission_tags %}
    {% user_has_permission user 'can_manage_students' as can_manage %}
    {% if can_manage %}
        <a href="...">Add Student</a>
    {% endif %}
    """
    return check_user_permission(user, permission_name)

@register.filter
def has_permission(user, permission_name):
    """
    Template filter to check if user has a specific permission.
    
    Usage in template:
    {% load permission_tags %}
    {% if user|has_permission:'can_manage_students' %}
        <a href="...">Add Student</a>
    {% endif %}
    """
    return check_user_permission(user, permission_name)

@register.inclusion_tag('school/permission_buttons.html')
def permission_buttons(user, object_type, object_id=None):
    """
    Inclusion tag that renders appropriate action buttons based on user permissions.
    
    Usage in template:
    {% load permission_tags %}
    {% permission_buttons user 'student' student.id %}
    """
    context = {
        'user': user,
        'object_type': object_type,
        'object_id': object_id,
    }
    
    # Add permission checks
    if object_type == 'student':
        context['can_manage'] = check_user_permission(user, 'can_manage_students')
    elif object_type == 'teacher':
        context['can_manage'] = check_user_permission(user, 'can_manage_teachers')
    elif object_type == 'course':
        context['can_manage'] = check_user_permission(user, 'can_manage_courses')
    elif object_type == 'exam':
        context['can_manage'] = check_user_permission(user, 'can_manage_exams')
    elif object_type == 'fee':
        context['can_manage'] = check_user_permission(user, 'can_manage_fees')
    else:
        context['can_manage'] = False
    
    context['can_view_reports'] = check_user_permission(user, 'can_view_reports')
    
    return context