from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse_lazy
from django.db import transaction, models
from django.utils import timezone
from django.contrib.auth.decorators import login_required
import uuid
from decimal import Decimal
from .models import Conversation, Message, MessageTemplate
from accounts.models import ReaderProfile
from wallet.models import Wallet, WalletLedger


class ConversationListView(LoginRequiredMixin, ListView):
    model = Conversation
    template_name = 'messaging/list.html'
    context_object_name = 'conversations'
    paginate_by = 20
    
    def get_queryset(self):
        return Conversation.objects.filter(
            participants=self.request.user
        ).prefetch_related('participants', 'messages').order_by('-last_message_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unread_count'] = self.get_queryset().filter(
            messages__is_read=False,
            messages__sender__ne=self.request.user
        ).distinct().count()
        return context


class ConversationDetailView(LoginRequiredMixin, DetailView):
    model = Conversation
    template_name = 'messaging/detail.html'
    context_object_name = 'conversation'
    
    def get_queryset(self):
        return Conversation.objects.filter(
            participants=self.request.user
        ).prefetch_related('messages', 'participants')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        conversation = self.get_object()
        
        # Mark messages as read
        conversation.messages.filter(
            is_read=False,
            sender__ne=self.request.user
        ).update(is_read=True, read_at=timezone.now())
        
        # Get other participant
        other_participant = conversation.participants.exclude(id=self.request.user.id).first()
        context['other_participant'] = other_participant
        
        # Check if other participant is a reader
        if other_participant.role == 'reader':
            try:
                context['reader_profile'] = other_participant.reader_profile
            except ReaderProfile.DoesNotExist:
                context['reader_profile'] = None
        
        return context


class ConversationCreateView(LoginRequiredMixin, CreateView):
    model = Conversation
    template_name = 'messaging/create.html'
    
    def form_valid(self, form):
        recipient = form.cleaned_data['recipient']
        initial_message = form.cleaned_data['message']
        
        # Check if conversation already exists
        existing_conversation = Conversation.objects.filter(
            participants__in=[self.request.user, recipient]
        ).annotate(
            participant_count=models.Count('participants')
        ).filter(participant_count=2).first()
        
        if existing_conversation:
            # Add message to existing conversation
            Message.objects.create(
                conversation=existing_conversation,
                sender=self.request.user,
                content=initial_message,
                message_type='free'
            )
            existing_conversation.last_message_at = timezone.now()
            existing_conversation.save()
            
            return JsonResponse({
                'success': True,
                'redirect_url': reverse_lazy('messaging:detail', kwargs={'pk': existing_conversation.id})
            })
        
        # Create new conversation
        with transaction.atomic():
            conversation = Conversation.objects.create(
                id=uuid.uuid4(),
                last_message_at=timezone.now()
            )
            conversation.participants.add(self.request.user, recipient)
            
            # Create initial message
            Message.objects.create(
                conversation=conversation,
                sender=self.request.user,
                content=initial_message,
                message_type='free'
            )
        
        return JsonResponse({
            'success': True,
            'redirect_url': reverse_lazy('messaging:detail', kwargs={'pk': conversation.id})
        })
    
    def form_invalid(self, form):
        return JsonResponse({
            'success': False,
            'errors': form.errors
        })


class MessageTemplateListView(LoginRequiredMixin, ListView):
    model = MessageTemplate
    template_name = 'messaging/templates.html'
    context_object_name = 'templates'
    
    def get_queryset(self):
        return MessageTemplate.objects.filter(
            reader=self.request.user,
            is_active=True
        ).order_by('name')


@login_required
def send_message(request, conversation_id):
    """Send a message in a conversation"""
    conversation = get_object_or_404(Conversation, id=conversation_id, participants=request.user)
    
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid request method")
    
    content = request.POST.get('content', '').strip()
    message_type = request.POST.get('message_type', 'free')
    
    if not content:
        return JsonResponse({'success': False, 'error': 'Message cannot be empty'})
    
    # Check if user is a reader and sending paid message
    if request.user.role == 'reader' and message_type == 'paid':
        # Get client (other participant)
        client = conversation.participants.exclude(id=request.user.id).first()
        
        # Get reader's paid reply rate
        try:
            reader_profile = request.user.reader_profile
            paid_reply_rate = reader_profile.paid_reply_rate or Decimal('5.00')
        except ReaderProfile.DoesNotExist:
            paid_reply_rate = Decimal('5.00')
        
        # Check if client has sufficient balance
        client_wallet, created = Wallet.objects.get_or_create(user=client)
        
        if client_wallet.balance < paid_reply_rate:
            return JsonResponse({
                'success': False,
                'error': f'Client has insufficient balance for paid reply (${paid_reply_rate})'
            })
        
        # Process payment
        with transaction.atomic():
            # Create ledger entry for client
            WalletLedger.objects.create(
                wallet=client_wallet,
                transaction_type='paid_reply',
                amount=paid_reply_rate,
                balance_after=client_wallet.balance - paid_reply_rate,
                description=f"Paid reply from {request.user.email}",
                idempotency_key=str(uuid.uuid4()),
            )
            
            # Update client wallet
            client_wallet.balance -= paid_reply_rate
            client_wallet.save()
            
            # Add earnings to reader
            reader_wallet, created = Wallet.objects.get_or_create(user=request.user)
            reader_earnings = paid_reply_rate * Decimal('0.7')  # 70% to reader
            
            WalletLedger.objects.create(
                wallet=reader_wallet,
                transaction_type='paid_reply_earnings',
                amount=reader_earnings,
                balance_after=reader_wallet.balance + reader_earnings,
                description=f"Paid reply earnings from conversation with {client.email}",
                idempotency_key=str(uuid.uuid4()),
            )
            
            reader_wallet.balance += reader_earnings
            reader_wallet.save()
    
    # Create message
    message = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        content=content,
        message_type=message_type
    )
    
    # Update conversation
    conversation.last_message_at = timezone.now()
    conversation.save()
    
    return JsonResponse({
        'success': True,
        'message': {
            'id': str(message.id),
            'content': message.content,
            'sender': message.sender.email,
            'created_at': message.created_at.isoformat(),
            'message_type': message.message_type,
            'is_paid': message.message_type == 'paid'
        }
    })


@login_required
def search_conversations(request):
    """Search conversations by participant name or message content"""
    query = request.GET.get('q', '')
    
    if not query:
        return JsonResponse({'conversations': []})
    
    conversations = Conversation.objects.filter(
        participants=request.user
    ).filter(
        models.Q(participants__first_name__icontains=query) |
        models.Q(participants__last_name__icontains=query) |
        models.Q(messages__content__icontains=query)
    ).prefetch_related('participants', 'messages').distinct()
    
    data = []
    for conversation in conversations:
        other_participant = conversation.participants.exclude(id=request.user.id).first()
        last_message = conversation.messages.order_by('-created_at').first()
        
        data.append({
            'id': str(conversation.id),
            'participant': other_participant.get_full_name() or other_participant.email,
            'last_message': last_message.content if last_message else '',
            'last_message_at': conversation.last_message_at.isoformat(),
            'unread_count': conversation.messages.filter(
                is_read=False,
                sender__ne=request.user
            ).count()
        })
    
    return JsonResponse({'conversations': data})


@login_required
def create_message_template(request):
    """Create a message template for readers"""
    if request.user.role != 'reader':
        return JsonResponse({'success': False, 'error': 'Only readers can create templates'})
    
    if request.method != 'POST':
        return HttpResponseBadRequest("Invalid request method")
    
    name = request.POST.get('name', '').strip()
    content = request.POST.get('content', '').strip()
    message_type = request.POST.get('message_type', 'free')
    
    if not name or not content:
        return JsonResponse({'success': False, 'error': 'Name and content are required'})
    
    template = MessageTemplate.objects.create(
        reader=request.user,
        name=name,
        content=content,
        message_type=message_type
    )
    
    return JsonResponse({
        'success': True,
        'template': {
            'id': str(template.id),
            'name': template.name,
            'content': template.content,
            'message_type': template.message_type
        }
    })


@login_required
def delete_message_template(request, template_id):
    """Delete a message template"""
    if request.user.role != 'reader':
        return JsonResponse({'success': False, 'error': 'Only readers can delete templates'})
    
    template = get_object_or_404(MessageTemplate, id=template_id, reader=request.user)
    
    template.is_active = False
    template.save()
    
    return JsonResponse({'success': True})
