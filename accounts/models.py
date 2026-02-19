from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
import uuid


class User(AbstractUser):
    ROLE_CHOICES = [
        ('client', 'Client'),
        ('reader', 'Reader'),
        ('admin', 'Admin'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='client')
    phone = models.CharField(max_length=20, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    profile_image = models.ImageField(upload_to='profile_images/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    is_verified = models.BooleanField(default=False)
    stripe_connect_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    
    class Meta:
        db_table = 'accounts_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.email} ({self.role})"
    
    @property
    def is_reader(self):
        return self.role == 'reader'
    
    @property
    def is_client(self):
        return self.role == 'client'
    
    @property
    def is_admin_user(self):
        return self.role == 'admin'


class ReaderProfile(models.Model):
    READER_STATUS = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('suspended', 'Suspended'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='reader_profile')
    status = models.CharField(max_length=20, choices=READER_STATUS, default='pending')
    display_name = models.CharField(max_length=100, unique=True)
    specialties = models.JSONField(default=list, help_text="List of specialties")
    experience_years = models.PositiveIntegerField(default=0)
    languages = models.JSONField(default=list, help_text="List of languages spoken")
    
    # Rates per minute
    text_rate = models.DecimalField(max_digits=6, decimal_places=2, default=0.99)
    voice_rate = models.DecimalField(max_digits=6, decimal_places=2, default=1.99)
    video_rate = models.DecimalField(max_digits=6, decimal_places=2, default=2.99)
    
    # Availability
    is_available = models.BooleanField(default=True)
    timezone = models.CharField(max_length=50, default='UTC')
    
    # Verification
    id_verified = models.BooleanField(default=False)
    background_checked = models.BooleanField(default=False)
    verification_documents = models.JSONField(default=list, help_text="List of document URLs")
    
    # Stats
    total_sessions = models.PositiveIntegerField(default=0)
    total_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_reader_profile'
        verbose_name = 'Reader Profile'
        verbose_name_plural = 'Reader Profiles'
    
    def __str__(self):
        return f"{self.display_name} ({self.status})"
    
    @property
    def is_approved(self):
        return self.status == 'approved'
    
    @property
    def average_rating_display(self):
        return f"{self.average_rating:.1f}" if self.average_rating > 0 else "No ratings"


class ReaderAvailability(models.Model):
    DAYS_OF_WEEK = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
    
    reader = models.ForeignKey(ReaderProfile, on_delete=models.CASCADE, related_name='availabilities')
    day_of_week = models.IntegerField(choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'accounts_reader_availability'
        unique_together = ['reader', 'day_of_week']
        verbose_name = 'Reader Availability'
        verbose_name_plural = 'Reader Availabilities'
    
    def __str__(self):
        return f"{self.reader.display_name} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"


class ReaderReview(models.Model):
    reader = models.ForeignKey(ReaderProfile, on_delete=models.CASCADE, related_name='reviews')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_reviews')
    session = models.ForeignKey('sessions.Session', on_delete=models.SET_NULL, null=True, blank=True)
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(max_length=1000, blank=True)
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'accounts_reader_review'
        unique_together = ['reader', 'client', 'session']
        verbose_name = 'Reader Review'
        verbose_name_plural = 'Reader Reviews'
    
    def __str__(self):
        return f"{self.client.email} - {self.reader.display_name} - {self.rating} stars"
