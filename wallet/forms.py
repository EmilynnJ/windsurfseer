from django import forms
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal
from .models import Wallet, Payout


class AddFundsForm(forms.Form):
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('5.00')),
            MaxValueValidator(Decimal('1000.00'))
        ],
        widget=forms.NumberInput(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Enter amount ($5.00 - $1000.00)',
                'min': '5.00',
                'max': '1000.00',
                'step': '0.01'
            }
        ),
        help_text='Minimum top-up: $5.00, Maximum: $1000.00'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs.update({
            'id': 'add-funds-amount'
        })


class WithdrawFundsForm(forms.ModelForm):
    class Meta:
        model = Payout
        fields = ['amount']
        widgets = {
            'amount': forms.NumberInput(
                attrs={
                    'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Enter withdrawal amount',
                    'min': '10.00',
                    'step': '0.01'
                }
            )
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].validators = [
            MinValueValidator(Decimal('10.00')),
            MaxValueValidator(Decimal('10000.00'))
        ]
        self.fields['amount'].help_text = 'Minimum withdrawal: $10.00'


class WalletTransferForm(forms.Form):
    recipient_email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Enter recipient email'
            }
        )
    )
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('1.00')),
            MaxValueValidator(Decimal('1000.00'))
        ],
        widget=forms.NumberInput(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Enter transfer amount',
                'min': '1.00',
                'max': '1000.00',
                'step': '0.01'
            }
        )
    )
    message = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                'class': 'w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Add a message (optional)',
                'rows': 3
            }
        )
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].help_text = 'Transfer limits: $1.00 - $1000.00'
