from django import template
from core.services.interface_i18n import traduire_interface

register = template.Library()


@register.simple_tag(takes_context=True)
def tr(context, texte):
    request = context.get("request")
    langue = request.session.get("interface_language", "fr") if request else "fr"
    return traduire_interface(texte, langue)
