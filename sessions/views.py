from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse_lazy
from django.db import transaction
from django.utils import timezone
from django.conf import settings
from django.contrib.auth.decorators import login_required
import uuid
import hashlib
from decimal import Decimal
from datetime import timedelta
from .models import Session, SessionEvent, ScheduledSession, ReaderSchedule, LiveStream, Gift, GiftTransaction
from .forms import SessionCreateForm, ScheduledSessionCreateForm, LiveStreamCreateForm
from .agora_service import agora_service, generate_session_tokens, generate_stream_tokens
from wallet.models import Wallet, WalletLedger


class SessionListView(LoginRequiredMixin, ListView):
    model = Session
    template_name = 'sessions/list.html'
    context_object_name = 'sessions'
    paginate_by = 20
    
    def get_queryset(self):
        if self.request.user.role == 'reader':
            return Session.objects.filter(reader=self.request.user).order_by('-created_at')
        else:
            return Session.objects.filter(client=self.request.user).order_by('-created_at')


class SessionDetailView(LoginRequiredMixin, DetailView):
    model = Session
    template_name = 'sessions/detail.html'
    context_object_name = 'session'
    
    def get_queryset(self):
        if self.request.user.role == 'reader':
            return Session.objects.filter(reader=self.request.user).prefetch_related('events')
        else:
            return Session.objects.filter(client=self.request.user).prefetch_related('events')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        session = self.get_object()
        
        # Get session events
        context['events'] = session.events.order_by('-timestamp')
        
        # Calculate current cost
        context['current_cost'] = session.total_cost
        
        # Check if user can reconnect
        if self.request.user == session.client:
            context['can_reconnect'] = session.can_reconnect() and session.status in ['reconnecting', 'paused']
        
        return context


class SessionCreateView(LoginRequiredMixin, CreateView):
    model = Session
    form_class = SessionCreateForm
    template_name = 'sessions/create.html'
    
    def form_valid(self, form):
        reader = form.cleaned_data['reader']
        session_type = form.cleaned_data['session_type']
        
        # Check if reader is available
        if not reader.is_available:
            form.add_error(None, 'This reader is currently not available')
            return self.form_invalid(form)
        
        # Check client wallet balance
        client_wallet, created = Wallet.objects.get_or_create(user=self.request.user)
        if client_wallet.balance < reader.get_rate(session_type):
            form.add_error(None, f'Insufficient balance. You need at least ${reader.get_rate(session_type)} to start a session.')
            return self.form_invalid(form)
        
        with transaction.atomic():
            # Create session
            session = Session.objects.create(
                client=self.request.user,
                reader=reader,
                session_type=session_type,
                rate_per_minute=reader.get_rate(session_type),
                agora_channel_name=generate_agora_channel_name(),
                status='created'
            )
            
            # Create session event
            SessionEvent.objects.create(
                session=session,
                event_type='created',
                description=f"Session created by {self.request.user.email}"
            )
            
        return JsonResponse({
            'success': True,
            'session_id': str(session.id),
            'redirect_url': reverse_lazy('sessions:detail', kwargs={'pk': session.id})
        })
    
    def form_invalid(self, form):
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })


@login_required
def start_session(request, pk):
    """Start a session and begin billing"""
    session = get_object_or_404(Session, pk=pk)
    
    # Check permissions
    if request.user != session.client:
        return HttpResponseBadRequest("Only the client can start the session")
    
    if session.status != 'created':
        return HttpResponseBadRequest("Session cannot be started")
    
    # Check wallet balance
    client_wallet = Wallet.objects.get(user=session.client)
    if client_wallet.balance < session.rate_per_minute:
        return JsonResponse({
            'success': False,
            'error': 'Insufficient balance to start session'
        })
    
    with transaction.atomic():
        # Update session status
        session.status = 'active'
        session.started_at = timezone.now()
        session.last_activity_at = timezone.now()
        session.save()
        
        # Create start event
        SessionEvent.objects.create(
            session=session,
            event_type='started',
            description="Session started"
        )
        
        # Generate Agora token
        token_data = generate_session_tokens(session, self.request.user)
        session.agora_token = token_data['token']
        session.agora_token_expires_at = token_data['expires_at']
        session.save()
        
        return JsonResponse({
            'success': True,
            'agora_token': token_data['token'],
            'channel_name': session.agora_channel_name,
            'rate_per_minute': str(session.rate_per_minute),
            'app_id': token_data['app_id'],
            'uid': token_data['uid']
        })


@login_required
def end_session(request, pk):
    """End a session and finalize billing"""
    session = get_object_or_404(Session, pk=pk)
    
    # Check permissions
    if request.user not in [session.client, session.reader]:
        return HttpResponseBadRequest("Invalid permissions")
    
    if session.status not in ['active', 'paused']:
        return HttpResponseBadRequest("Session is not active")
    
    with transaction.atomic():
        # Calculate final billing
        if session.started_at:
            duration_minutes = Decimal((timezone.now() - session.started_at).total_seconds() / 60)
            billed_minutes = duration_minutes.quantize(Decimal('0.01'))
            total_cost = billed_minutes * session.rate_per_minute
            
            # Update session
            session.ended_at = timezone.now()
            session.total_minutes = duration_minutes
            session.billed_minutes = billed_minutes
            session.status = 'ended'
            session.save()
            
            # Create billing ledger entry
            client_wallet = Wallet.objects.get(user=session.client)
            
            # Don't charge more than available balance
            charge_amount = min(total_cost, client_wallet.balance)
            
            WalletLedger.objects.create(
                wallet=client_wallet,
                transaction_type='session_charge',
                amount=charge_amount,
                balance_after=client_wallet.balance - charge_amount,
                description=f"Session with {session.reader.email} - {billed_minutes} minutes @ ${session.rate_per_minute}/min",
                session_id=session.id,
                idempotency_key=str(uuid.uuid4()),
            )
            
            # Update wallet
            client_wallet.balance -= charge_amount
            client_wallet.save()
            
            # Create reader earnings entry
            reader_wallet, created = Wallet.objects.get_or_create(user=session.reader)
            reader_earnings = charge_amount * Decimal('0.7')  # 70% to reader
            
            WalletLedger.objects.create(
                wallet=reader_wallet,
                transaction_type='session_earnings',
                amount=reader_earnings,
                balance_after=reader_wallet.balance + reader_earnings,
                description=f"Earnings from session with {session.client.email}",
                session_id=session.id,
                idempotency_key=str(uuid.uuid4()),
            )
            
            # Update reader wallet
            reader_wallet.balance += reader_earnings
            reader_wallet.save()
            
            # Create end event
            SessionEvent.objects.create(
                session=session,
                event_type='ended',
                description=f"Session ended by {request.user.email}",
                data={
                    'duration_minutes': float(duration_minutes),
                    'billed_minutes': float(billed_minutes),
                    'total_cost': float(total_cost),
                    'charge_amount': float(charge_amount),
                    'reader_earnings': float(reader_earnings)
                }
            )
            
            return JsonResponse({
                'success': True,
                'duration_minutes': float(duration_minutes),
                'billed_minutes': float(billed_minutes),
                'total_cost': float(total_cost),
                'charge_amount': float(charge_amount)
            })
        
        else:
            # Session was never started
            session.status = 'cancelled'
            session.save()
            
            SessionEvent.objects.create(
                session=session,
                event_type='ended',
                description="Session cancelled (never started)"
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Session cancelled'
            })


@login_required
def pause_session(request, pk):
    """Pause a session"""
    session = get_object_or_404(Session, pk=pk)
    
    # Check permissions
    if request.user != session.client:
        return HttpResponseBadRequest("Only the client can pause the session")
    
    if session.status != 'active':
        return HttpResponseBadRequest("Session is not active")
    
    with transaction.atomic():
        session.status = 'paused'
        session.last_activity_at = timezone.now()
        session.save()
        
        SessionEvent.objects.create(
            session=session,
            event_type='paused',
            description="Session paused by client"
        )
        
        return JsonResponse({'success': True})


@login_required
def resume_session(request, pk):
    """Resume a paused session"""
    session = get_object_or_404(Session, pk=pk)
    
    # Check permissions
    if request.user != session.client:
        return HttpResponseBadRequest("Only the client can resume the session")
    
    if session.status != 'paused':
        return HttpResponseBadRequest("Session is not paused")
    
    # Check wallet balance
    client_wallet = Wallet.objects.get(user=session.client)
    if client_wallet.balance < session.rate_per_minute:
        return JsonResponse({
            'success': False,
            'error': 'Insufficient balance to resume session'
        })
    
    with transaction.atomic():
        session.status = 'active'
        session.last_activity_at = timezone.now()
        
        # Refresh Agora token if needed
        if session.agora_token_expires_at and session.agora_token_expires_at < timezone.now() + timedelta(minutes=30):
            token_data = generate_session_tokens(session, self.request.user)
            session.agora_token = token_data['token']
            session.agora_token_expires_at = token_data['expires_at']
            session.save()
        
        SessionEvent.objects.create(
            session=session,
            event_type='resumed',
            description="Session resumed by client"
        )
        
        return JsonResponse({
            'success': True,
            'agora_token': session.agora_token,
            'app_id': token_data.get('app_id') if 'token_data' in locals() else None
        })


@login_required
def session_billing_tick(request, pk):
    """Process billing tick for active session"""
    session = get_object_or_404(Session, pk=pk)
    
    if session.status != 'active':
        return JsonResponse({'success': False, 'error': 'Session not active'})
    
    # Check wallet balance
    client_wallet = Wallet.objects.get(user=session.client)
    
    if client_wallet.balance < session.rate_per_minute:
        # Auto-pause due to insufficient funds
        with transaction.atomic():
            session.status = 'paused'
            session.auto_ended_insufficient_funds = True
            session.save()
            
            SessionEvent.objects.create(
                session=session,
                event_type='insufficient_funds',
                description="Session auto-paused due to insufficient funds"
            )
            
            return JsonResponse({
                'success': False,
                'error': 'Session paused due to insufficient funds',
                'auto_paused': True
            })
    
    # Process one minute of billing
    with transaction.atomic():
        session.billed_minutes += Decimal('1')
        session.last_activity_at = timezone.now()
        session.save()
        
        # Charge for one minute
        WalletLedger.objects.create(
            wallet=client_wallet,
            transaction_type='session_charge',
            amount=session.rate_per_minute,
            balance_after=client_wallet.balance - session.rate_per_minute,
            description=f"Session billing tick - 1 minute with {session.reader.email}",
            session_id=session.id,
            idempotency_key=str(uuid.uuid4()),
        )
        
        # Update wallet
        client_wallet.balance -= session.rate_per_minute
        client_wallet.save()
        
        # Add reader earnings
        reader_wallet, created = Wallet.objects.get_or_create(user=session.reader)
        reader_earnings = session.rate_per_minute * Decimal('0.7')
        
        WalletLedger.objects.create(
            wallet=reader_wallet,
            transaction_type='session_earnings',
            amount=reader_earnings,
            balance_after=reader_wallet.balance + reader_earnings,
            description=f"Billing tick earnings from session with {session.client.email}",
            session_id=session.id,
            idempotency_key=str(uuid.uuid4()),
        )
        
        reader_wallet.balance += reader_earnings
        reader_wallet.save()
        
        # Create billing event
        SessionEvent.objects.create(
            session=session,
            event_type='billing_tick',
            description="Billing tick processed",
            data={
                'minute': int(session.billed_minutes),
                'charge': float(session.rate_per_minute),
                'reader_earnings': float(reader_earnings),
                'client_balance': float(client_wallet.balance)
            }
        )
        
        return JsonResponse({
            'success': True,
            'billed_minutes': float(session.billed_minutes),
            'client_balance': float(client_wallet.balance),
            'can_continue': client_wallet.balance >= session.rate_per_minute
        })


class ScheduledSessionListView(LoginRequiredMixin, ListView):
    model = ScheduledSession
    template_name = 'sessions/scheduled_list.html'
    context_object_name = 'scheduled_sessions'
    paginate_by = 20
    
    def get_queryset(self):
        if self.request.user.role == 'reader':
            return ScheduledSession.objects.filter(reader=self.request.user).order_by('scheduled_start')
        else:
            return ScheduledSession.objects.filter(client=self.request.user).order_by('scheduled_start')


class ScheduledSessionDetailView(LoginRequiredMixin, DetailView):
    model = ScheduledSession
    template_name = 'sessions/scheduled_detail.html'
    context_object_name = 'scheduled_session'
    
    def get_queryset(self):
        if self.request.user.role == 'reader':
            return ScheduledSession.objects.filter(reader=self.request.user)
        else:
            return ScheduledSession.objects.filter(client=self.request.user)


class ScheduledSessionCreateView(LoginRequiredMixin, CreateView):
    model = ScheduledSession
    form_class = ScheduledSessionCreateForm
    template_name = 'sessions/scheduled_create.html'
    success_url = reverse_lazy('sessions:scheduled-list')
    
    def form_valid(self, form):
        form.instance.client = self.request.user
        
        # Check reader availability
        reader = form.cleaned_data['reader']
        if not reader.is_available:
            form.add_error('reader', 'This reader is not available for scheduling')
            return self.form_invalid(form)
        
        # Check for conflicts
        start_time = form.cleaned_data['scheduled_start']
        duration = form.cleaned_data['duration_minutes']
        end_time = start_time + timedelta(minutes=duration)
        
        conflicts = ScheduledSession.objects.filter(
            reader=reader,
            scheduled_start__lt=end_time,
            scheduled_start__gte=start_time - timedelta(minutes=duration),
            status__in=['scheduled', 'confirmed']
        ).exclude(pk=self.object.pk if self.object.pk else None)
        
        if conflicts.exists():
            form.add_error('scheduled_start', 'This time slot conflicts with an existing booking')
            return self.form_invalid(form)
        
        return super().form_valid(form)


class LiveStreamListView(LoginRequiredMixin, ListView):
    model = LiveStream
    template_name = 'sessions/livestream_list.html'
    context_object_name = 'streams'
    paginate_by = 20
    
    def get_queryset(self):
        if self.request.user.role == 'reader':
            return LiveStream.objects.filter(reader=self.request.user).order_by('-created_at')
        else:
            return LiveStream.objects.filter(status='live').order_by('-created_at')


class LiveStreamDetailView(LoginRequiredMixin, DetailView):
    model = LiveStream
    template_name = 'sessions/livestream_detail.html'
    context_object_name = 'stream'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        stream = self.get_object()
        
        # Get stream gifts
        context['gifts'] = stream.gifts.order_by('-created_at')[:20]
        
        # Check if user can access premium stream
        if stream.stream_type == 'premium' and self.request.user != stream.reader:
            context['needs_payment'] = True
        
        return context


class LiveStreamCreateView(LoginRequiredMixin, CreateView):
    model = LiveStream
    form_class = LiveStreamCreateForm
    template_name = 'sessions/livestream_create.html'
    success_url = reverse_lazy('sessions:livestream-list')
    
    def form_valid(self, form):
        form.instance.reader = self.request.user
        form.instance.agora_channel_name = generate_agora_channel_name()
        
        return super().form_valid(form)


class LiveStreamStartView(LoginRequiredMixin, UpdateView):
    model = LiveStream
    template_name = 'sessions/livestream_start.html'
    
    def get_object(self):
        return get_object_or_404(LiveStream, pk=self.kwargs['pk'], reader=self.request.user)
    
    def form_valid(self, form):
        stream = self.get_object()
        
        # Generate streaming tokens
        host_tokens = generate_stream_tokens(stream, self.request.user, is_host=True)
        
        stream.status = 'live'
        stream.started_at = timezone.now()
        stream.agora_streaming_token = host_tokens['token']
        stream.save()
        
        return JsonResponse({
            'success': True,
            'streaming_token': host_tokens['token'],
            'channel_name': stream.agora_channel_name,
            'app_id': host_tokens['app_id']
        })


class LiveStreamEndView(LoginRequiredMixin, UpdateView):
    model = LiveStream
    template_name = 'sessions/livestream_end.html'
    
    def get_object(self):
        return get_object_or_404(LiveStream, pk=self.kwargs['pk'], reader=self.request.user)
    
    def form_valid(self, form):
        stream = self.get_object()
        
        stream.status = 'ended'
        stream.ended_at = timezone.now()
        stream.save()
        
        # Calculate duration
        if stream.started_at:
            duration = (stream.ended_at - stream.started_at).total_seconds() / 60
            stream.total_gifts_value = stream.gifts.aggregate(
                total=models.Sum('price')
            )['total__sum'] or 0
            
            # Update reader earnings
            reader_wallet, created = Wallet.objects.get_or_create(user=stream.reader)
            reader_earnings = stream.total_gifts_value * Decimal('0.7')
            
            WalletLedger.objects.create(
                wallet=reader_wallet,
                transaction_type='gift_earnings',
                amount=reader_earnings,
                balance_after=reader_wallet.balance + reader_earnings,
                description=f"Gift earnings from livestream",
                idempotency_key=str(uuid.uuid4()),
            )
            
            reader_wallet.balance += reader_earnings
            reader_wallet.save()
        
        return JsonResponse({
            'success': True,
            'duration_minutes': duration if 'duration' in locals() else 0,
            'total_gifts_value': float(stream.total_gifts_value)
        })


class GiftListView(LoginRequiredMixin, ListView):
    model = Gift
    template_name = 'sessions/gift_list.html'
    context_object_name = 'gifts'
    paginate_by = 50
    
    def get_queryset(self):
        return Gift.objects.filter(is_active=True).order_by('order', 'price')


class SendGiftView(LoginRequiredMixin, CreateView):
    model = GiftTransaction
    template_name = 'sessions/send_gift.html'
    
    def form_valid(self, form):
        gift = form.cleaned_data['gift']
        recipient = form.cleaned_data['recipient']
        message = form.cleaned_data.get('message', '')
        
        # Check sender balance
        sender_wallet = Wallet.objects.get(user=self.request.user)
        if sender_wallet.balance < gift.price:
            form.add_error('gift', 'Insufficient balance to send this gift')
            return self.form_invalid(form)
        
        with transaction.atomic():
            # Create gift transaction
            GiftTransaction.objects.create(
                gift=gift,
                sender=self.request.user,
                recipient=recipient,
                price=gift.price,
                reader_earnings=gift.price * Decimal('0.7'),
                platform_fee=gift.price * Decimal('0.3'),
                message=message
            )
            
            # Deduct from sender wallet
            WalletLedger.objects.create(
                wallet=sender_wallet,
                transaction_type='gift_sent',
                amount=gift.price,
                balance_after=sender_wallet.balance - gift.price,
                description=f"Gift sent to {recipient.email}",
                gift_id=gift.id,
                idempotency_key=str(uuid.uuid4()),
            )
            
            sender_wallet.balance -= gift.price
            sender_wallet.save()
            
            # Add to recipient wallet
            recipient_wallet, created = Wallet.objects.get_or_create(user=recipient)
            reader_earnings = gift.price * Decimal('0.7')
            
            WalletLedger.objects.create(
                wallet=recipient_wallet,
                transaction_type='gift_received',
                amount=reader_earnings,
                balance_after=recipient_wallet.balance + reader_earnings,
                description=f"Gift received from {self.request.user.email}",
                gift_id=gift.id,
                idempotency_key=str(uuid.uuid4()),
            )
            
            recipient_wallet.balance += reader_earnings
            recipient_wallet.save()
        
        return JsonResponse({
            'success': True,
            'gift_name': gift.name,
            'amount': float(gift.price),
            'recipient': recipient.email
        })
    
    def form_invalid(self, form):
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })


def generate_agora_channel_name():
    """Generate unique Agora channel name"""
    timestamp = str(int(timezone.now().timestamp()))
    random_str = str(uuid.uuid4())[:8]
    return f"soulseer_{timestamp}_{random_str}"


def generate_agora_token(channel_name, user_id):
    """Generate Agora token for channel access"""
    # This would integrate with Agora SDK
    # For now, return a mock token
    token_data = {
        'channel': channel_name,
        'uid': str(user_id),
        'exp': int((timezone.now() + timedelta(hours=1)).timestamp())
    }
    
    # In production, use actual Agora token generation
    return f"mock_token_{hashlib.md5(str(token_data).encode()).hexdigest()}"
