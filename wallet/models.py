from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wallet')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default='USD')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'wallet_wallet'
        verbose_name = 'Wallet'
        verbose_name_plural = 'Wallets'
    
    def __str__(self):
        return f"{self.user.email} - ${self.balance}"
    
    @property
    def formatted_balance(self):
        return f"${self.balance:.2f}"


class WalletLedger(models.Model):
    TRANSACTION_TYPES = [
        ('topup', 'Top Up'),
        ('session_charge', 'Session Charge'),
        ('gift', 'Gift'),
        ('refund', 'Refund'),
        ('adjustment', 'Adjustment'),
        ('payout', 'Payout'),
        ('commission', 'Commission'),
        ('gift_received', 'Gift Received'),
        ('session_earning', 'Session Earning'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='ledger_entries')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    balance_after = models.DecimalField(max_digits=10, decimal_places=2)
    
    # References
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    stripe_charge_id = models.CharField(max_length=100, blank=True)
    stripe_refund_id = models.CharField(max_length=100, blank=True)
    stripe_transfer_id = models.CharField(max_length=100, blank=True)
    session_id = models.UUIDField(null=True, blank=True)
    gift_id = models.UUIDField(null=True, blank=True)
    marketplace_order_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    description = models.TextField(max_length=500, blank=True)
    idempotency_key = models.CharField(max_length=100, unique=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'wallet_ledger'
        verbose_name = 'Wallet Ledger'
        verbose_name_plural = 'Wallet Ledger'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['wallet', 'created_at']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['idempotency_key']),
        ]
    
    def __str__(self):
        return f"{self.wallet.user.email} - {self.transaction_type} - ${self.amount}"
    
    @property
    def is_credit(self):
        return self.transaction_type in ['topup', 'gift_received', 'session_earning', 'refund']
    
    @property
    def is_debit(self):
        return not self.is_credit


class Payout(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payouts', limit_choices_to={'role': 'reader'})
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Stripe Connect
    stripe_transfer_id = models.CharField(max_length=100, blank=True)
    stripe_payout_id = models.CharField(max_max_length=100, blank=True)
    
    # Period covered
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    # Breakdown
    session_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gift_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    commission_fees = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    platform_fees = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Admin notes
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'wallet_payout'
        verbose_name = 'Payout'
        verbose_name_plural = 'Payouts'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.reader.email} - ${self.amount} ({self.status})"
    
    @property
    def net_amount(self):
        return self.amount - self.commission_fees - self.platform_fees


class TransactionEvent(models.Model):
    EVENT_TYPES = [
        ('payment_intent.succeeded', 'Payment Intent Succeeded'),
        ('payment_intent.payment_failed', 'Payment Intent Failed'),
        ('charge.succeeded', 'Charge Succeeded'),
        ('charge.failed', 'Charge Failed'),
        ('charge.dispute.created', 'Charge Dispute Created'),
        ('charge.refunded', 'Charge Refunded'),
        ('transfer.created', 'Transfer Created'),
        ('transfer.failed', 'Transfer Failed'),
        ('payout.created', 'Payout Created'),
        ('payout.failed', 'Payout Failed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stripe_event_id = models.CharField(max_length=100, unique=True, db_index=True)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPES)
    processed = models.BooleanField(default=False)
    
    # Event data
    raw_data = models.JSONField()
    processed_data = models.JSONField(default=dict, blank=True)
    
    # Processing results
    success = models.BooleanField(null=True)
    error_message = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'wallet_transaction_event'
        verbose_name = 'Transaction Event'
        verbose_name_plural = 'Transaction Events'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.event_type} - {self.stripe_event_id}"
