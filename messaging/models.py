from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_as_client')
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='conversations_as_reader', limit_choices_to={'role': 'reader'})
    
    # Metadata
    last_message_at = models.DateTimeField(null=True, blank=True)
    last_message_preview = models.TextField(max_length=100, blank=True)
    unread_client_count = models.PositiveIntegerField(default=0)
    unread_reader_count = models.PositiveIntegerField(default=0)
    
    # Status
    is_active = models.BooleanField(default=True)
    is_archived_by_client = models.BooleanField(default=False)
    is_archived_by_reader = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_conversation'
        verbose_name = 'Conversation'
        verbose_name_plural = 'Conversations'
        unique_together = ['client', 'reader']
        ordering = ['-last_message_at', '-created_at']
        indexes = [
            models.Index(fields=['client', 'is_active']),
            models.Index(fields=['reader', 'is_active']),
            models.Index(fields=['last_message_at']),
        ]
    
    def __str__(self):
        return f"{self.client.email} - {self.reader.email}"
    
    def mark_as_read(self, user):
        if user == self.client:
            self.unread_client_count = 0
        elif user == self.reader:
            self.unread_reader_count = 0
        self.save(update_fields=['unread_client_count', 'unread_reader_count'])


class Message(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('file', 'File'),
        ('system', 'System'),
    ]
    
    REPLY_TYPES = [
        ('free', 'Free'),
        ('paid', 'Paid'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='text')
    reply_type = models.CharField(max_length=10, choices=REPLY_TYPES, default='free')
    
    content = models.TextField()
    attachment_url = models.URLField(blank=True)
    attachment_name = models.CharField(max_length=255, blank=True)
    
    # Payment tracking for paid replies
    is_paid = models.BooleanField(default=False)
    paid_amount = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    wallet_ledger_entry = models.UUIDField(null=True, blank=True)
    
    # Status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    is_deleted_by_sender = models.BooleanField(default=False)
    is_deleted_by_recipient = models.BooleanField(default=False)
    
    # Agora RTM integration
    agora_message_id = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_message'
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['is_paid']),
        ]
    
    def __str__(self):
        return f"{self.sender.email} to {self.recipient.email}: {self.content[:50]}"
    
    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
            
            # Update conversation unread counts
            if self.recipient == self.conversation.client:
                self.conversation.unread_client_count = max(0, self.conversation.unread_client_count - 1)
            else:
                self.conversation.unread_reader_count = max(0, self.conversation.unread_reader_count - 1)
            self.conversation.save(update_fields=['unread_client_count', 'unread_reader_count'])


class MessageTemplate(models.Model):
    TEMPLATE_TYPES = [
        ('greeting', 'Greeting'),
        ('farewell', 'Farewell'),
        ('busy', 'Busy Response'),
        ('payment_request', 'Payment Request'),
        ('info_request', 'Info Request'),
    ]
    
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='message_templates', limit_choices_to={'role': 'reader'})
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPES)
    content = models.TextField()
    
    # Usage tracking
    usage_count = models.PositiveIntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_message_template'
        verbose_name = 'Message Template'
        verbose_name_plural = 'Message Templates'
        unique_together = ['reader', 'name']
        ordering = ['template_type', 'name']
    
    def __str__(self):
        return f"{self.reader.email} - {self.name}"
    
    def mark_used(self):
        self.usage_count += 1
        self.last_used_at = timezone.now()
        self.save(update_fields=['usage_count', 'last_used_at'])


class MessageAttachment(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='message_attachments/')
    original_name = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    mime_type = models.CharField(max_length=100)
    
    # Processing status
    is_processed = models.BooleanField(default=False)
    thumbnail_url = models.URLField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'messaging_message_attachment'
        verbose_name = 'Message Attachment'
        verbose_name_plural = 'Message Attachments'
    
    def __str__(self):
        return f"{self.message.id} - {self.original_name}"


class ConversationSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='conversation_settings')
    
    # Notification preferences
    email_notifications = models.BooleanField(default=True)
    push_notifications = models.BooleanField(default=True)
    sound_notifications = models.BooleanField(default=True)
    
    # Auto-reply settings
    auto_reply_enabled = models.BooleanField(default=False)
    auto_reply_message = models.TextField(blank=True)
    auto_reply_delay_minutes = models.PositiveIntegerField(default=5)
    
    # Paid reply settings
    default_reply_type = models.CharField(max_length=10, choices=Message.REPLY_TYPES, default='free')
    paid_reply_price = models.DecimalField(max_digits=6, decimal_places=2, default=2.99)
    
    # Privacy settings
    allow_file_sharing = models.BooleanField(default=True)
    allow_image_sharing = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'messaging_conversation_settings'
        verbose_name = 'Conversation Settings'
        verbose_name_plural = 'Conversation Settings'
    
    def __str__(self):
        return f"{self.user.email} Settings"
