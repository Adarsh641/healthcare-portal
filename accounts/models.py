from django.db import models
from django.contrib.auth.models import User, Group
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    ROLE_CITIZEN = 'Citizen'
    ROLE_STAFF = 'Facility Staff'
    ROLE_HEALTH_ADMIN = 'Health Administrator'
    ROLE_SYS_ADMIN = 'System Administrator'

    ROLE_CHOICES = [
        (ROLE_CITIZEN, 'Citizen'),
        (ROLE_STAFF, 'Facility Staff'),
        (ROLE_HEALTH_ADMIN, 'Health Administrator'),
        (ROLE_SYS_ADMIN, 'System Administrator'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    mobile_number = models.CharField(max_length=15, blank=True)
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default=ROLE_CITIZEN)
    district = models.CharField(max_length=100, blank=True)
    assigned_facility = models.ForeignKey(
        'facilities.Facility',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff_members',
        help_text='Only applicable for Facility Staff'
    )
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'

    def __str__(self):
        return f"{self.full_name or self.user.username} ({self.role})"

    @property
    def is_citizen(self):
        return self.role == self.ROLE_CITIZEN

    @property
    def is_facility_staff(self):
        return self.role == self.ROLE_STAFF

    @property
    def is_health_admin(self):
        return self.role == self.ROLE_HEALTH_ADMIN

    @property
    def is_system_admin(self):
        return self.role == self.ROLE_SYS_ADMIN or self.user.is_superuser

    @property
    def is_admin_or_higher(self):
        return self.role in [self.ROLE_HEALTH_ADMIN, self.ROLE_SYS_ADMIN] or self.user.is_superuser


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        role = UserProfile.ROLE_SYS_ADMIN if instance.is_superuser else UserProfile.ROLE_CITIZEN
        UserProfile.objects.get_or_create(
            user=instance,
            defaults={
                'full_name': instance.get_full_name() or instance.username,
                'email': instance.email,
                'role': role
            }
        )
