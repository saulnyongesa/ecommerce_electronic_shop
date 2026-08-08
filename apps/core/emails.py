from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template import TemplateDoesNotExist
from django.template.loader import render_to_string


def send_templated_email(to_email, subject, template_base, context):
    text_body = render_to_string(f'{template_base}.txt', context)
    email = EmailMultiAlternatives(subject, text_body, settings.DEFAULT_FROM_EMAIL, [to_email])

    try:
        html_body = render_to_string(f'{template_base}.html', context)
    except TemplateDoesNotExist:
        html_body = None

    if html_body:
        email.attach_alternative(html_body, 'text/html')

    email.send()
