# core/templatetags/custom_filters.py

from django import template

register = template.Library()

@register.filter(name='get_item')
def get_item(value, dictionary):
    """Allows dictionary lookup: {{ key | get_item:dictionary }}"""
    # Fix ensures 'dictionary' is treated as the dict and 'value' as the key
    if hasattr(dictionary, 'get'):
        return dictionary.get(value)
    return None