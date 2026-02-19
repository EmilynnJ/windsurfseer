from django.shortcuts import render, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse_lazy
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import stripe
import uuid
from decimal import Decimal
from .models import Wallet, WalletLedger, Payout
from .forms import AddFundsForm, WithdrawFundsForm


class WalletDetailView(LoginRequiredMixin, DetailView):
    model = Wallet
    template_name = 'wallet/detail.html'
    context_object_name = 'wallet'
    
    def get_object(self):
        wallet, created = Wallet.objects.get_or_create(user=self.request.user)
        return wallet
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        wallet = self.get_object()
        
        # Get recent transactions
        context['recent_transactions'] = wallet.ledger_entries.order_by('-created_at')[:20]
        
        # Calculate available balance
        context['available_balance'] = wallet.balance
        
        # Get pending payouts
        context['pending_payouts'] = Payout.objects.filter(
            reader=self.request.user,
            status__in=['pending', 'processing']
        ).order_by('-created_at')
        
        return context


class WalletLedgerListView(LoginRequiredMixin, ListView):
    model = WalletLedger
    template_name = 'wallet/transactions.html'
    context_object_name = 'transactions'
    paginate_by = 50
    
    def get_queryset(self):
        wallet = get_object_or_404(Wallet, user=self.request.user)
        return wallet.ledger_entries.all().order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        wallet = get_object_or_404(Wallet, user=self.request.user)
        context['wallet'] = wallet
        return context


class AddFundsView(LoginRequiredMixin, CreateView):
    model = WalletLedger
    form_class = AddFundsForm
    template_name = 'wallet/add_funds.html'
    
    def form_valid(self, form):
        wallet, created = Wallet.objects.get_or_create(user=self.request.user)
        
        # Create Stripe payment intent
        try:
            payment_intent = stripe.PaymentIntent.create(
                amount=int(form.cleaned_data['amount'] * 100),  # Convert to cents
                currency='usd',
                metadata={
                    'user_id': str(self.request.user.id),
                    'wallet_id': str(wallet.id),
                },
                automatic_payment_methods={
                    'enabled': True,
                },
            )
            
            # Create pending ledger entry
            ledger_entry = WalletLedger.objects.create(
                wallet=wallet,
                transaction_type='top_up',
                amount=form.cleaned_data['amount'],
                balance_after=wallet.balance,  # Will be updated after webhook
                description=f"Top-up of ${form.cleaned_data['amount']}",
                stripe_payment_intent_id=payment_intent.id,
                idempotency_key=str(uuid.uuid4()),
                metadata={'payment_intent_client_secret': payment_intent.client_secret}
            )
            
            return JsonResponse({
                'success': True,
                'client_secret': payment_intent.client_secret,
                'ledger_entry_id': str(ledger_entry.id)
            })
            
        except stripe.error.StripeError as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    def form_invalid(self, form):
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })


class WithdrawFundsView(LoginRequiredMixin, CreateView):
    model = Payout
    form_class = WithdrawFundsForm
    template_name = 'wallet/withdraw.html'
    success_url = reverse_lazy('wallet:payouts')
    
    def form_valid(self, form):
        wallet = get_object_or_404(Wallet, user=self.request.user)
        
        # Check if user has sufficient balance
        if wallet.balance < form.cleaned_data['amount']:
            form.add_error('amount', 'Insufficient balance')
            return self.form_invalid(form)
        
        # Check minimum withdrawal amount
        min_amount = Decimal('10.00')  # $10 minimum
        if form.cleaned_data['amount'] < min_amount:
            form.add_error('amount', f'Minimum withdrawal amount is ${min_amount}')
            return self.form_invalid(form)
        
        with transaction.atomic():
            # Create ledger entry for withdrawal
            WalletLedger.objects.create(
                wallet=wallet,
                transaction_type='withdrawal',
                amount=form.cleaned_data['amount'],
                balance_after=wallet.balance - form.cleaned_data['amount'],
                description=f"Withdrawal of ${form.cleaned_data['amount']}",
                idempotency_key=str(uuid.uuid4()),
            )
            
            # Update wallet balance
            wallet.balance -= form.cleaned_data['amount']
            wallet.save()
            
            # Create payout record
            payout = Payout.objects.create(
                reader=self.request.user,
                amount=form.cleaned_data['amount'],
                status='pending',
                period_start=timezone.now() - timezone.timedelta(days=30),
                period_end=timezone.now(),
            )
            
            # Process Stripe transfer (if reader has Connect account)
            if self.request.user.stripe_connect_id:
                try:
                    transfer = stripe.Transfer.create(
                        amount=int(form.cleaned_data['amount'] * 100 * Decimal('0.7')),  # 70% to reader
                        currency='usd',
                        destination=self.request.user.stripe_connect_id,
                        metadata={
                            'payout_id': str(payout.id),
                            'reader_id': str(self.request.user.id),
                        }
                    )
                    
                    payout.stripe_transfer_id = transfer.id
                    payout.status = 'processing'
                    payout.save()
                    
                except stripe.error.StripeError as e:
                    # Log error but keep payout as pending for manual review
                    payout.admin_notes = f"Stripe transfer failed: {str(e)}"
                    payout.save()
            
            return super().form_valid(form)


class PayoutListView(LoginRequiredMixin, ListView):
    model = Payout
    template_name = 'wallet/payouts.html'
    context_object_name = 'payouts'
    paginate_by = 20
    
    def get_queryset(self):
        return Payout.objects.filter(reader=self.request.user).order_by('-created_at')


@csrf_exempt
@require_http_methods(["POST"])
def stripe_webhook(request):
    """Handle Stripe webhooks for payment processing"""
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError as e:
        return HttpResponseBadRequest("Invalid payload")
    except stripe.error.SignatureVerificationError as e:
        return HttpResponseBadRequest("Invalid signature")
    
    # Process the event
    if event['type'] == 'payment_intent.succeeded':
        handle_payment_succeeded(event['data']['object'])
    elif event['type'] == 'payment_intent.payment_failed':
        handle_payment_failed(event['data']['object'])
    elif event['type'] == 'charge.dispute.created':
        handle_chargeback_created(event['data']['object'])
    elif event['type'] == 'transfer.paid':
        handle_transfer_paid(event['data']['object'])
    
    return JsonResponse({'status': 'success'})


def handle_payment_succeeded(payment_intent):
    """Handle successful payment intent"""
    # Find the ledger entry
    try:
        ledger_entry = WalletLedger.objects.get(
            stripe_payment_intent_id=payment_intent['id'],
            transaction_type='top_up'
        )
        
        # Check if already processed (idempotency)
        if ledger_entry.balance_after != ledger_entry.wallet.balance:
            # Already processed
            return
        
        # Update wallet balance
        with transaction.atomic():
            wallet = ledger_entry.wallet
            wallet.balance += ledger_entry.amount
            wallet.save()
            
            # Update ledger entry
            ledger_entry.balance_after = wallet.balance
            ledger_entry.description += " - Payment confirmed"
            ledger_entry.save()
            
    except WalletLedger.DoesNotExist:
        # Create new ledger entry if not found
        user_id = payment_intent['metadata'].get('user_id')
        if user_id:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            
            try:
                user = User.objects.get(id=user_id)
                wallet, created = Wallet.objects.get_or_create(user=user)
                
                amount = Decimal(payment_intent['amount']) / Decimal('100')
                
                WalletLedger.objects.create(
                    wallet=wallet,
                    transaction_type='top_up',
                    amount=amount,
                    balance_after=wallet.balance + amount,
                    description=f"Top-up of ${amount}",
                    stripe_payment_intent_id=payment_intent['id'],
                    idempotency_key=str(uuid.uuid4()),
                )
                
                # Update wallet
                wallet.balance += amount
                wallet.save()
                
            except User.DoesNotExist:
                pass  # Log error


def handle_payment_failed(payment_intent):
    """Handle failed payment intent"""
    try:
        ledger_entry = WalletLedger.objects.get(
            stripe_payment_intent_id=payment_intent['id'],
            transaction_type='top_up'
        )
        
        # Mark as failed
        ledger_entry.description += f" - Payment failed: {payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')}"
        ledger_entry.save()
        
    except WalletLedger.DoesNotExist:
        pass


def handle_chargeback_created(charge):
    """Handle chargeback/dispute"""
    # Find the original payment
    try:
        ledger_entry = WalletLedger.objects.get(
            stripe_charge_id=charge['id'],
            transaction_type='top_up'
        )
        
        # Create chargeback entry
        with transaction.atomic():
            wallet = ledger_entry.wallet
            amount = Decimal(charge['amount']) / Decimal('100')
            
            WalletLedger.objects.create(
                wallet=wallet,
                transaction_type='chargeback',
                amount=amount,
                balance_after=max(wallet.balance - amount, Decimal('0')),
                description=f"Chargeback for ${amount}",
                stripe_charge_id=charge['id'],
                idempotency_key=str(uuid.uuid4()),
            )
            
            # Update wallet (but don't go negative)
            wallet.balance = max(wallet.balance - amount, Decimal('0'))
            wallet.save()
            
    except WalletLedger.DoesNotExist:
        pass


def handle_transfer_paid(transfer):
    """Handle successful transfer to reader"""
    try:
        payout = Payout.objects.get(stripe_transfer_id=transfer['id'])
        
        # Update payout status
        payout.status = 'completed'
        payout.completed_at = timezone.now()
        payout.save()
        
    except Payout.DoesNotExist:
        pass
