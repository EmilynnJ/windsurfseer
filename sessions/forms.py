from django import forms
from django.core.validators import MinValueValidator
from decimal import Decimal
from .models import Session, ScheduledSession, LiveStream, Gift, GiftTransaction
from accounts.models import ReaderProfile


class SessionCreateForm(forms.Form):
    reader = forms.ModelChoiceField(
        queryset=ReaderProfile.objects.none(),
        widget=forms.Select(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'id': 'session-reader'
            }
        )
    )
    session_type = forms.ChoiceField(
        choices=[
            ('text', 'Text Session'),
            ('voice', 'Voice Session'),
            ('video', 'Video Session')
        ],
        widget=forms.RadioSelect(
            attrs={
                'class': 'space-y-2',
                'id': 'session-type'
            }
        )
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter available readers
        self.fields['reader'].queryset = ReaderProfile.objects.filter(
            status='approved',
            is_available=True
        ).select_related('user').order_by('user__first_name')


class ScheduledSessionCreateForm(forms.ModelForm):
    class Meta:
        model = ScheduledSession
        fields = ['reader', 'scheduled_start', 'duration_minutes', 'session_type', 'client_notes']
        widgets = {
            'reader': forms.Select(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'id': 'scheduled-reader'
                }
            ),
            'scheduled_start': forms.DateTimeInput(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'id': 'scheduled-start'
                }
            ),
            'duration_minutes': forms.Select(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'id': 'scheduled-duration'
                }
            ),
            'session_type': forms.RadioSelect(
                attrs={
                    'class': 'space-y-2',
                    'id': 'scheduled-type'
                }
            ),
            'client_notes': forms.Textarea(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Add any notes for the reader...',
                    'rows': 4
                }
            )
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter available readers
        self.fields['reader'].queryset = ReaderProfile.objects.filter(
            status='approved',
            is_available=True
        ).select_related('user').order_by('user__first_name')


class LiveStreamCreateForm(forms.ModelForm):
    class Meta:
        model = LiveStream
        fields = ['title', 'description', 'stream_type', 'scheduled_start', 'is_free', 'access_price']
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Enter stream title',
                    'id': 'stream-title'
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Describe your stream...',
                    'rows': 4
                }
            ),
            'stream_type': forms.Select(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'id': 'stream-type'
                }
            ),
            'scheduled_start': forms.DateTimeInput(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'id': 'stream-start'
                }
            ),
            'is_free': forms.CheckboxInput(
                attrs={
                    'class': 'w-4 h-4 text-pink-600 focus:ring-pink-500 border-gray-300 rounded',
                    'id': 'stream-free'
                }
            ),
            'access_price': forms.NumberInput(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Enter access price',
                    'min': '1.00',
                    'step': '0.01'
                }
            )
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['access_price'].widget.attrs['disabled'] = 'disabled'
        self.fields['access_price'].help_text = 'Set to 0 for free streams, or enable paid access'


class SendGiftForm(forms.Form):
    gift = forms.ModelChoiceField(
        queryset=Gift.objects.filter(is_active=True).order_by('price'),
        widget=forms.Select(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'id': 'gift-select'
            }
        )
    )
    recipient = forms.ModelChoiceField(
        queryset=ReaderProfile.objects.filter(status='approved', is_available=True),
        widget=forms.Select(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'id': 'gift-recipient'
            }
        )
    )
    message = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.Textarea(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Add a message with your gift...',
                'rows': 3
            }
        )
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['gift'].queryset = Gift.objects.filter(is_active=True).order_by('order', 'price')
        self.fields['recipient'].queryset = ReaderProfile.objects.filter(
            status='approved',
            is_available=True
        ).select_related('user').order_by('user__first_name')
