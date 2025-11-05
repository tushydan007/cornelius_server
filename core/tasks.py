import logging
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task
def send_order_confirmation_email(order_id, user_email):
    """Send order confirmation email"""
    try:
        subject = "Order Confirmation"
        message = (
            f"Your order #{order_id} has been confirmed. Thank you for your purchase!"
        )
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user_email]

        send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        logger.info(
            f"Order confirmation email sent to {user_email} for order {order_id}"
        )
        return True
    except Exception as e:
        logger.error(f"Error sending order confirmation email: {str(e)}")
        return False


@shared_task
def send_welcome_email(user_email):
    """Send welcome email to new users"""
    try:
        subject = "Welcome to Our Store!"
        message = (
            "Thank you for registering with us. We hope you enjoy shopping with us!"
        )
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = [user_email]

        send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        logger.info(f"Welcome email sent to {user_email}")
        return True
    except Exception as e:
        logger.error(f"Error sending welcome email: {str(e)}")
        return False
