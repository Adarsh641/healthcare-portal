from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'


class CustomUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'get_full_name', 'get_role', 'get_district', 'is_staff')
    list_filter = ('profile__role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'profile__full_name', 'profile__district', 'profile__mobile_number')

    @admin.display(description='Full Name')
    def get_full_name(self, obj):
        return obj.profile.full_name if hasattr(obj, 'profile') else obj.get_full_name()

    @admin.display(description='Role')
    def get_role(self, obj):
        return obj.profile.role if hasattr(obj, 'profile') else '-'

    @admin.display(description='District')
    def get_district(self, obj):
        return obj.profile.district if hasattr(obj, 'profile') else '-'


admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'role', 'district', 'assigned_facility', 'mobile_number', 'created_date')
    list_filter = ('role', 'district', 'created_date')
    search_fields = ('full_name', 'user__username', 'email', 'mobile_number', 'district')
    autocomplete_fields = ('assigned_facility',)
