from django.contrib import admin
from django.utils.html import format_html
from .models import Wallet, WalletLedger, Payout, TransactionEvent


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user_email', 'formatted_balance', 'currency', 'is_active', 'created_at')
    list_filter = ('currency', 'is_active', 'created_at')
    search_fields = ('user__email',)
    ordering = ('-created_at',)
    
    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User'


@admin.register(WalletLedger)
class WalletLedgerAdmin(admin.ModelAdmin):
    list_display = ('wallet_user', 'transaction_type', 'amount', 'balance_after', 'created_at')
    list_filter = ('transaction_type', 'created_at')
    search_fields = ('wallet__user__email', 'description')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Transaction Details', {
            'fields': ('wallet', 'transaction_type', 'amount', 'balance_after', 'description')
        }),
        ('References', {
            'fields': ('stripe_payment_intent_id', 'stripe_charge_id', 'stripe_refund_id', 
                     'stripe_transfer_id', 'session_id', 'gift_id', 'marketplace_order_id'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('idempotency_key', 'metadata'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('idempotency_key',)
    
    def wallet_user(self, obj):
        return obj.wallet.user.email
    wallet_user.short_description = 'User'
    
    def amount_display(self, obj):
        color = 'green' if obj.is_credit else 'red'
        sign = '+' if obj.is_credit else '-'
        return format_html(f'<span style="color: {color}">{sign}${obj.amount}</span>')
    amount_display.short_description = 'Amount'


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ('reader_email', 'amount', 'status', 'period_start', 'period_end', 'created_at')
    list_filter = ('status', 'created_at', 'period_start')
    search_fields = ('reader__email',)
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('reader', 'amount', 'status', 'period_start', 'period_end')
        }),
        ('Stripe Integration', {
            'fields': ('stripe_transfer_id', 'stripe_payout_id'),
            'classes': ('collapse',)
        }),
        ('Financial Breakdown', {
            'fields': ('session_earnings', 'gift_earnings', 'commission_fees', 'platform_fees')
        }),
        ('Admin', {
            'fields': ('admin_notes',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'processed_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'processed_at', 'completed_at')
    
    def reader_email(self, obj):
        return obj.reader.email
    reader_email.short_description = 'Reader'
    
    def net_amount_display(self, obj):
        return f"${obj.net_amount:.2f}"
    net_amount_display.short_description = 'Net Amount'


@admin.register(TransactionEvent)
class TransactionEventAdmin(admin.ModelAdmin):
    list_display = ('event_type', 'stripe_event_id', 'processed', 'success', 'created_at')
    list_filter = ('event_type', 'processed', 'success', 'created_at')
    search_fields = ('stripe_event_id',)
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Event Info', {
            'fields': ('stripe_event_id', 'event_type', 'processed', 'success')
        }),
        ('Data', {
            'fields': ('raw_data', 'processed_data'),
            'classes': ('collapse',)
        }),
        ('Processing', {
            'fields': ('error_message', 'processed_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('stripe_event_id', 'created_at', 'processed_at')
