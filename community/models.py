from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class Forum(models.Model):
    FORUM_TYPES = [
        ('public', 'Public'),
        ('private', 'Private'),
        ('readers_only', 'Readers Only'),
        ('clients_only', 'Clients Only'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    forum_type = models.CharField(max_length=20, choices=FORUM_TYPES, default='public')
    
    # Ordering and display
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    # Moderation
    require_approval = models.BooleanField(default=False)
    auto_moderate = models.BooleanField(default=True)
    
    # Statistics
    thread_count = models.PositiveIntegerField(default=0)
    post_count = models.PositiveIntegerField(default=0)
    last_thread_at = models.DateTimeField(null=True, blank=True)
    last_post_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_forum'
        verbose_name = 'Forum'
        verbose_name_plural = 'Forums'
        ordering = ['order', 'name']
    
    def __str__(self):
        return self.name
    
    def update_stats(self):
        self.thread_count = self.threads.count()
        self.post_count = Post.objects.filter(thread__forum=self).count()
        
        last_thread = self.threads.order_by('-created_at').first()
        if last_thread:
            self.last_thread_at = last_thread.created_at
            last_post = last_thread.posts.order_by('-created_at').first()
            if last_post:
                self.last_post_at = last_post.created_at
        
        self.save(update_fields=['thread_count', 'post_count', 'last_thread_at', 'last_post_at'])


class Thread(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('locked', 'Locked'),
        ('pinned', 'Pinned'),
        ('hidden', 'Hidden'),
        ('deleted', 'Deleted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    forum = models.ForeignKey(Forum, on_delete=models.CASCADE, related_name='threads')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_threads')
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Attachments
    attachments = models.JSONField(default=list, help_text="List of file URLs")
    
    # Statistics
    view_count = models.PositiveIntegerField(default=0)
    reply_count = models.PositiveIntegerField(default=0)
    last_reply_at = models.DateTimeField(null=True, blank=True)
    last_reply_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='last_replies')
    
    # Moderation
    is_approved = models.BooleanField(default=True)
    moderated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='moderated_threads')
    moderated_at = models.DateTimeField(null=True, blank=True)
    moderation_notes = models.TextField(blank=True)
    
    # SEO
    slug = models.SlugField(max_length=200, unique=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_thread'
        verbose_name = 'Thread'
        verbose_name_plural = 'Threads'
        ordering = ['-last_reply_at', '-created_at']
        indexes = [
            models.Index(fields=['forum', 'status']),
            models.Index(fields=['author']),
            models.Index(fields=['created_at']),
            models.Index(fields=['is_approved']),
        ]
    
    def __str__(self):
        return f"{self.title} in {self.forum.name}"
    
    def update_reply_stats(self):
        self.reply_count = self.posts.count() - 1  # Exclude original post
        last_reply = self.posts.order_by('-created_at').first()
        if last_reply and last_reply != self.posts.first():
            self.last_reply_at = last_reply.created_at
            self.last_reply_by = last_reply.author
        self.save(update_fields=['reply_count', 'last_reply_at', 'last_reply_by'])


class Post(models.Model):
    POST_TYPES = [
        ('original', 'Original Post'),
        ('reply', 'Reply'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('hidden', 'Hidden'),
        ('deleted', 'Deleted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='posts')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_posts')
    
    post_type = models.CharField(max_length=20, choices=POST_TYPES, default='reply')
    content = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Attachments
    attachments = models.JSONField(default=list, help_text="List of file URLs")
    
    # Reply structure
    parent_post = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    # Moderation
    is_approved = models.BooleanField(default=True)
    moderated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='moderated_posts')
    moderated_at = models.DateTimeField(null=True, blank=True)
    moderation_notes = models.TextField(blank=True)
    
    # Flags
    is_edited = models.BooleanField(default=False)
    edited_at = models.DateTimeField(null=True, blank=True)
    edit_reason = models.CharField(max_length=200, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_post'
        verbose_name = 'Post'
        verbose_name_plural = 'Posts'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['thread', 'created_at']),
            models.Index(fields=['author']),
            models.Index(fields=['parent_post']),
            models.Index(fields=['is_approved']),
        ]
    
    def __str__(self):
        return f"Post by {self.author.email} in {self.thread.title}"
    
    def mark_as_edited(self, reason=''):
        self.is_edited = True
        self.edited_at = timezone.now()
        self.edit_reason = reason
        self.save(update_fields=['is_edited', 'edited_at', 'edit_reason'])


class Flag(models.Model):
    REASON_CHOICES = [
        ('spam', 'Spam'),
        ('inappropriate', 'Inappropriate Content'),
        ('harassment', 'Harassment'),
        ('off_topic', 'Off Topic'),
        ('duplicate', 'Duplicate'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewed', 'Reviewed'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='flags_made')
    
    # What was flagged
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, null=True, blank=True, related_name='flags')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True, related_name='flags')
    
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Review
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='flags_reviewed')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'community_flag'
        verbose_name = 'Flag'
        verbose_name_plural = 'Flags'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['thread']),
            models.Index(fields=['post']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        target = self.thread or self.post
        return f"Flag by {self.reporter.email} on {target}"


class ForumRole(models.Model):
    ROLE_CHOICES = [
        ('moderator', 'Moderator'),
        ('admin', 'Administrator'),
        ('vip', 'VIP Member'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_roles')
    forum = models.ForeignKey(Forum, on_delete=models.CASCADE, related_name='roles', null=True, blank=True)  # null = global role
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    
    # Permissions
    can_moderate_threads = models.BooleanField(default=False)
    can_moderate_posts = models.BooleanField(default=False)
    can_pin_threads = models.BooleanField(default=False)
    can_lock_threads = models.BooleanField(default=False)
    can_hide_content = models.BooleanField(default=False)
    can_ban_users = models.BooleanField(default=False)
    
    granted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='granted_forum_roles')
    granted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'community_forum_role'
        verbose_name = 'Forum Role'
        verbose_name_plural = 'Forum Roles'
        unique_together = ['user', 'forum', 'role']
    
    def __str__(self):
        forum_name = self.forum.name if self.forum else 'Global'
        return f"{self.user.email} - {self.role} in {forum_name}"
    
    @property
    def is_expired(self):
        return self.expires_at and timezone.now() > self.expires_at


class UserBan(models.Model):
    BAN_TYPES = [
        ('temporary', 'Temporary'),
        ('permanent', 'Permanent'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_bans')
    banned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='banned_users')
    
    ban_type = models.CharField(max_length=20, choices=BAN_TYPES)
    reason = models.TextField()
    
    # Scope
    forum = models.ForeignKey(Forum, on_delete=models.CASCADE, null=True, blank=True)  # null = global ban
    
    # Duration
    expires_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    lifted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='lifted_bans')
    lifted_at = models.DateTimeField(null=True, blank=True)
    lift_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'community_user_ban'
        verbose_name = 'User Ban'
        verbose_name_plural = 'User Bans'
        ordering = ['-created_at']
    
    def __str__(self):
        forum_name = f" in {self.forum.name}" if self.forum else ""
        return f"{self.user.email} banned{forum_name}"
    
    @property
    def is_expired(self):
        return self.expires_at and timezone.now() > self.expires_at
    
    def lift_ban(self, lifted_by, reason=''):
        self.is_active = False
        self.lifted_by = lifted_by
        self.lifted_at = timezone.now()
        self.lift_reason = reason
        self.save(update_fields=['is_active', 'lifted_by', 'lifted_at', 'lift_reason'])


class ForumSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='forum_subscriptions')
    forum = models.ForeignKey(Forum, on_delete=models.CASCADE, related_name='subscribers')
    
    # Notification preferences
    email_notifications = models.BooleanField(default=True)
    new_thread_notifications = models.BooleanField(default=True)
    reply_notifications = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'community_forum_subscription'
        verbose_name = 'Forum Subscription'
        verbose_name_plural = 'Forum Subscriptions'
        unique_together = ['user', 'forum']
    
    def __str__(self):
        return f"{self.user.email} subscribed to {self.forum.name}"


class ThreadSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='thread_subscriptions')
    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='subscribers')
    
    # Notification preferences
    email_notifications = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'community_thread_subscription'
        verbose_name = 'Thread Subscription'
        verbose_name_plural = 'Thread Subscriptions'
        unique_together = ['user', 'thread']
    
    def __str__(self):
        return f"{self.user.email} subscribed to {self.thread.title}"
