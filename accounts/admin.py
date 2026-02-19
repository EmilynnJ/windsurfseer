from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User, ReaderProfile, ReaderAvailability, ReaderReview


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'role', 'is_verified', 'is_active', 'date_joined')
    list_filter = ('role', 'is_verified', 'is_active', 'date_joined')
    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'phone', 'date_of_birth', 'profile_image', 'bio')}),
        ('Role & Permissions', {'fields': ('role', 'is_verified', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Stripe', {'fields': ('stripe_connect_id',)}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'first_name', 'last_name', 'role', 'password1', 'password2'),
        }),
    )


@admin.register(ReaderProfile)
class ReaderProfileAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'user_email', 'status', 'average_rating', 'total_sessions', 'total_earnings', 'is_available')
    list_filter = ('status', 'is_available', 'id_verified', 'background_checked')
    search_fields = ('display_name', 'user__email')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('user', 'display_name', 'status', 'bio')
        }),
        ('Professional Details', {
            'fields': ('specialties', 'experience_years', 'languages')
        }),
        ('Rates', {
            'fields': ('text_rate', 'voice_rate', 'video_rate')
        }),
        ('Availability', {
            'fields': ('is_available', 'timezone')
        }),
        ('Verification', {
            'fields': ('id_verified', 'background_checked', 'verification_documents')
        }),
        ('Statistics', {
            'fields': ('total_sessions', 'total_earnings', 'average_rating', 'review_count'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('total_sessions', 'total_earnings', 'average_rating', 'review_count')
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Email'
    
    def average_rating_display(self, obj):
        if obj.average_rating > 0:
            return f"{obj.average_rating:.1f} ⭐"
        return "No ratings"
    average_rating_display.short_description = 'Rating'


@admin.register(ReaderAvailability)
class ReaderAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('reader_display_name', 'day_of_week', 'start_time', 'end_time', 'is_available')
    list_filter = ('day_of_week', 'is_available')
    search_fields = ('reader__display_name',)
    
    def reader_display_name(self, obj):
        return obj.reader.display_name
    reader_display_name.short_description = 'Reader'


@admin.register(ReaderReview)
class ReaderReviewAdmin(admin.ModelAdmin):
    list_display = ('reader_display_name', 'client_email', 'rating', 'session_id', 'is_public', 'created_at')
    list_filter = ('rating', 'is_public', 'created_at')
    search_fields = ('reader__display_name', 'client__email')
    
    fieldsets = (
        ('Review Details', {
            'fields': ('reader', 'client', 'session', 'rating', 'comment')
        }),
        ('Settings', {
            'fields': ('is_public',)
        }),
    )
    
    def reader_display_name(self, obj):
        return obj.reader.display_name
    reader_display_name.short_description = 'Reader'
    
    def client_email(self, obj):
        return obj.client.email
    client_email.short_description = 'Client'
    
    def session_id(self, obj):
        return obj.session_id if obj.session else 'N/A'
    session_id.short_description = 'Session'
