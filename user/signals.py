import logging
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from core.models import Customer

User = get_user_model()
logger = logging.getLogger(__name__)


@receiver(post_save, sender=User)
def create_customer_profile(sender, instance, created, **kwargs):
    """Create customer profile when user is created"""
    if created:
        try:
            Customer.objects.create(user=instance)
            logger.info(f"Customer profile created for user: {instance.email}")
        except Exception as e:
            logger.error(
                f"Error creating customer profile for {instance.email}: {str(e)}"
            )


@receiver(post_save, sender=User)
def update_customer_profile(sender, instance, created, **kwargs):
    """Update customer profile when user is updated"""
    if not created:
        try:
            customer, _ = Customer.objects.get_or_create(user=instance)
            logger.debug(f"Customer profile updated for user: {instance.email}")
        except Exception as e:
            logger.error(
                f"Error updating customer profile for {instance.email}: {str(e)}"
            )
