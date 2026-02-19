from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class Session(models.Model):
    SESSION_TYPES = [
        ('text', 'Text'),
        ('voice', 'Voice'),
        ('video', 'Video'),
    ]
    
    SESSION_STATUS = [
        ('created', 'Created'),
        ('waiting', 'Waiting'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('reconnecting', 'Reconnecting'),
        ('ended', 'Ended'),
        ('finalized', 'Finalized'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='client_sessions')
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reader_sessions', limit_choices_to={'role': 'reader'})
    
    session_type = models.CharField(max_length=10, choices=SESSION_TYPES)
    status = models.CharField(max_length=20, choices=SESSION_STATUS, default='created')
    
    # Rate information (copied from reader profile at session start)
    rate_per_minute = models.DecimalField(max_digits=6, decimal_places=2)
    
    # Timing
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    
    # Duration tracking
    total_minutes = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    billed_minutes = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    
    # Agora integration
    agora_channel_name = models.CharField(max_length=100, unique=True, db_index=True)
    agora_token = models.TextField(blank=True)
    agora_token_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Session summary
    summary = models.TextField(blank=True)
    client_notes = models.TextField(blank=True)
    reader_notes = models.TextField(blank=True)
    
    # Flags
    auto_ended_insufficient_funds = models.BooleanField(default=False)
    reconnection_count = models.IntegerField(default=0)
    max_reconnections = models.IntegerField(default=3)
    
    class Meta:
        db_table = 'sessions_session'
        verbose_name = 'Session'
        verbose_name_plural = 'Sessions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['client', 'status']),
            models.Index(fields=['reader', 'status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['agora_channel_name']),
        ]
    
    def __str__(self):
        return f"{self.client.email} - {self.reader.email} ({self.session_type})"
    
    @property
    def is_active(self):
        return self.status in ['active', 'paused', 'reconnecting']
    
    @property
    def is_ended(self):
        return self.status in ['ended', 'finalized', 'cancelled']
    
    @property
    def duration_minutes(self):
        if self.started_at and self.ended_at:
            return (self.ended_at - self.started_at).total_seconds() / 60
        return 0
    
    @property
    def total_cost(self):
        return self.billed_minutes * self.rate_per_minute
    
    def can_reconnect(self):
        return self.reconnection_count < self.max_reconnections


class SessionEvent(models.Model):
    EVENT_TYPES = [
        ('created', 'Session Created'),
        ('started', 'Session Started'),
        ('paused', 'Session Paused'),
        ('resumed', 'Session Resumed'),
        ('ended', 'Session Ended'),
        ('reconnected', 'Session Reconnected'),
        ('billing_tick', 'Billing Tick'),
        ('insufficient_funds', 'Insufficient Funds'),
        ('token_refreshed', 'Agora Token Refreshed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    
    # Event data
    data = models.JSONField(default=dict, blank=True)
    description = models.TextField(blank=True)
    
    # Timing
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'sessions_session_event'
        verbose_name = 'Session Event'
        verbose_name_plural = 'Session Events'
        ordering = ['timestamp']
        indexes = [
            models.Index(fields=['session', 'timestamp']),
            models.Index(fields=['event_type']),
        ]
    
    def __str__(self):
        return f"{self.session.id} - {self.event_type}"


class ScheduledSession(models.Model):
    DURATION_CHOICES = [
        (15, '15 minutes'),
        (30, '30 minutes'),
        (45, '45 minutes'),
        (60, '60 minutes'),
    ]
    
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
        ('no_show', 'No Show'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_sessions')
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='scheduled_sessions_reader', limit_choices_to={'role': 'reader'})
    
    # Scheduling
    scheduled_start = models.DateTimeField()
    duration_minutes = models.IntegerField(choices=DURATION_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    
    # Pricing (flat rate)
    flat_rate = models.DecimalField(max_digits=8, decimal_places=2)
    
    # Session type
    session_type = models.CharField(max_length=10, choices=Session.SESSION_TYPES)
    
    # Payment
    paid = models.BooleanField(default=False)
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Cancellation
    cancelled_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='cancelled_sessions')
    cancellation_reason = models.TextField(blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    client_notes = models.TextField(blank=True)
    reader_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Link to actual session when it starts
    actual_session = models.OneToOneField(Session, on_delete=models.SET_NULL, null=True, blank=True, related_name='scheduled_session')
    
    class Meta:
        db_table = 'sessions_scheduled_session'
        verbose_name = 'Scheduled Session'
        verbose_name_plural = 'Scheduled Sessions'
        ordering = ['scheduled_start']
        indexes = [
            models.Index(fields=['reader', 'scheduled_start']),
            models.Index(fields=['client', 'scheduled_start']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.client.email} - {self.reader.email} at {self.scheduled_start}"
    
    @property
    def scheduled_end(self):
        from datetime import timedelta
        return self.scheduled_start + timedelta(minutes=self.duration_minutes)
    
    @property
    def is_past(self):
        return timezone.now() > self.scheduled_end
    
    @property
    def can_cancel(self):
        from datetime import timedelta
        return self.scheduled_start > timezone.now() + timedelta(hours=24)
    
    @property
    def refund_percentage(self):
        from datetime import timedelta
        hours_until = (self.scheduled_start - timezone.now()).total_seconds() / 3600
        
        if hours_until > 48:
            return 100
        elif hours_until > 24:
            return 50
        else:
            return 0


class ReaderSchedule(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='schedule_slots', limit_choices_to={'role': 'reader'})
    
    # Time slot
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    
    # Status
    is_available = models.BooleanField(default=True)
    is_booked = models.BooleanField(default=False)
    
    # Booking reference
    scheduled_session = models.OneToOneField(ScheduledSession, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Recurrence for repeating schedules
    is_recurring = models.BooleanField(default=False)
    recurrence_pattern = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sessions_reader_schedule'
        verbose_name = 'Reader Schedule'
        verbose_name_plural = 'Reader Schedules'
        ordering = ['start_time']
        indexes = [
            models.Index(fields=['reader', 'start_time']),
            models.Index(fields=['is_available', 'start_time']),
        ]
    
    def __str__(self):
        return f"{self.reader.email} - {self.start_time} to {self.end_time}"
    
    @property
    def duration_minutes(self):
        return (self.end_time - self.start_time).total_seconds() / 60


class LiveStream(models.Model):
    STREAM_TYPES = [
        ('public', 'Public'),
        ('private', 'Private'),
        ('premium', 'Premium'),
    ]
    
    STREAM_STATUS = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('ended', 'Ended'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='live_streams', limit_choices_to={'role': 'reader'})
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    stream_type = models.CharField(max_length=20, choices=STREAM_TYPES, default='public')
    status = models.CharField(max_length=20, choices=STREAM_STATUS, default='scheduled')
    
    # Scheduling
    scheduled_start = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # Agora streaming
    agora_channel_name = models.CharField(max_length=100, unique=True, db_index=True)
    agora_streaming_token = models.TextField(blank=True)
    agora_host_token = models.TextField(blank=True)
    
    # Access control
    is_free = models.BooleanField(default=True)
    access_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    # Viewer stats
    viewer_count = models.PositiveIntegerField(default=0)
    peak_viewer_count = models.PositiveIntegerField(default=0)
    total_gifts_value = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Thumbnail
    thumbnail = models.ImageField(upload_to='stream_thumbnails/', null=True, blank=True)
    
    # Recording
    is_recording = models.BooleanField(default=False)
    recording_url = models.URLField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'sessions_live_stream'
        verbose_name = 'Live Stream'
        verbose_name_plural = 'Live Streams'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reader', 'status']),
            models.Index(fields=['stream_type', 'status']),
            models.Index(fields=['scheduled_start']),
            models.Index(fields=['is_live']),
        ]
    
    def __str__(self):
        return f"{self.title} by {self.reader.email}"
    
    @property
    def is_live(self):
        return self.status == 'live'
    
    @property
    def is_scheduled(self):
        return self.status == 'scheduled'
    
    @property
    def duration_minutes(self):
        if self.started_at and self.ended_at:
            return (self.ended_at - self.started_at).total_seconds() / 60
        return 0


class Gift(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    
    # Visual
    icon_url = models.URLField()
    animation_url = models.URLField(blank=True)
    
    # Pricing
    price = models.DecimalField(max_digits=6, decimal_places=2)
    reader_share = models.DecimalField(max_digits=5, decimal_places=2, default=0.70)  # 70%
    platform_share = models.DecimalField(max_digits=5, decimal_places=2, default=0.30)  # 30%
    
    # Ordering
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'sessions_gift'
        verbose_name = 'Gift'
        verbose_name_plural = 'Gifts'
        ordering = ['order', 'price']
    
    def __str__(self):
        return f"{self.name} (${self.price})"


class GiftTransaction(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    gift = models.ForeignKey(Gift, on_delete=models.CASCADE, related_name='transactions')
    
    # Participants
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_gifts')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_gifts', limit_choices_to={'role': 'reader'})
    
    # Context
    live_stream = models.ForeignKey(LiveStream, on_delete=models.CASCADE, null=True, blank=True, related_name='gifts')
    session = models.ForeignKey(Session, on_delete=models.CASCADE, null=True, blank=True, related_name='gifts')
    
    # Financial
    price = models.DecimalField(max_digits=6, decimal_places=2)
    reader_earnings = models.DecimalField(max_digits=6, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=6, decimal_places=2)
    
    # Payment tracking
    wallet_ledger_entry = models.UUIDField(null=True, blank=True)
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    
    # Message
    message = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'sessions_gift_transaction'
        verbose_name = 'Gift Transaction'
        verbose_name_plural = 'Gift Transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
            models.Index(fields=['live_stream']),
            models.Index(fields=['session']),
        ]
    
    def __str__(self):
        return f"{self.sender.email} sent {self.gift.name} to {self.recipient.email}"


class StreamViewer(models.Model):
    live_stream = models.ForeignKey(LiveStream, on_delete=models.CASCADE, related_name='viewers')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='stream_views')
    
    # Access
    has_paid = models.BooleanField(default=False)
    payment_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    wallet_ledger_entry = models.UUIDField(null=True, blank=True)
    
    # Timing
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    total_watch_time = models.PositiveIntegerField(default=0)  # in seconds
    
    # Interaction
    gifts_sent_value = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    message_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        db_table = 'sessions_stream_viewer'
        verbose_name = 'Stream Viewer'
        verbose_name_plural = 'Stream Viewers'
        unique_together = ['live_stream', 'user']
        indexes = [
            models.Index(fields=['live_stream', 'joined_at']),
            models.Index(fields=['user', 'joined_at']),
        ]
    
    def __str__(self):
        return f"{self.user.email} viewing {self.live_stream.title}"
