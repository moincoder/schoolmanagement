"""
Custom error views for schoolmanagement project
"""
from django.shortcuts import render
from django.http import HttpResponseForbidden, HttpResponseNotFound, HttpResponseServerError


def custom_403(request, exception=None):
    """Custom 403 Forbidden page"""
    context = {
        'title': 'Access Denied - 403',
        'user': request.user if hasattr(request, 'user') else None,
    }
    return HttpResponseForbidden(render(request, '403.html', context))


def custom_404(request, exception=None):
    """Custom 404 Not Found page"""
    context = {
        'title': 'Page Not Found - 404',
        'user': request.user if hasattr(request, 'user') else None,
    }
    return HttpResponseNotFound(render(request, '404.html', context))


def custom_500(request, exception=None):
    """Custom 500 Server Error page"""
    context = {
        'title': 'Server Error - 500',
        'user': request.user if hasattr(request, 'user') else None,
    }
    return HttpResponseServerError(render(request, '500.html', context))