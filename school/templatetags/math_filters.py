from django import template

register = template.Library()

@register.filter
def percentage(value, total):
    """Calculate percentage from value and total"""
    try:
        return round((float(value) / float(total)) * 100, 1)
    except (ValueError, ZeroDivisionError):
        return 0

@register.filter
def multiply(value, multiplier):
    """Multiply two values"""
    try:
        return float(value) * float(multiplier)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, divisor):
    """Divide two values"""
    try:
        return float(value) / float(divisor)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0

@register.filter
def pkr_currency(value):
    """Format value as PKR currency"""
    try:
        return f"PKR {float(value):,.2f}"
    except (ValueError, TypeError):
        return f"PKR 0.00"