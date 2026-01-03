from django import template

register = template.Library()

@register.filter
def cfa(value):
    try:
        return f"{int(value):,}".replace(",", " ") + " CFA"
    except Exception:
        return f"{value} CFA"
"""
@register.simple_tag
def active(request, name):
    if request.resolver_match and request.resolver_match.url_name == name:
        return "active"
    return ""
"""

@register.simple_tag(takes_context=True)
def active(context, name):
    request = context.get("request")
    if request and getattr(request, "resolver_match", None) and request.resolver_match.url_name == name:
        return "active"
    return ""