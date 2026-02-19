from django import forms
from django.contrib.auth import get_user_model
from .models import Conversation, MessageTemplate

User = get_user_model()


class ConversationCreateForm(forms.Form):
    recipient = forms.ModelChoiceField(
        queryset=User.objects.none(),
        widget=forms.Select(
            attrs={
                'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Select recipient'
            }
        )
    )
    message = forms.CharField(
        widget=forms.Textarea(
            attrs={
                'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Type your message...',
                'rows': 4
            }
        )
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter out current user from recipient choices
        if 'user' in kwargs:
            user = kwargs.pop('user')
            self.fields['recipient'].queryset = User.objects.exclude(id=user.id)


class MessageForm(forms.Form):
    content = forms.CharField(
        widget=forms.Textarea(
            attrs={
                'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Type your message...',
                'rows': 3
            }
        )
    )
    message_type = forms.ChoiceField(
        choices=[
            ('free', 'Free Reply'),
            ('paid', 'Paid Reply ($5.00)')
        ],
        widget=forms.RadioSelect(
            attrs={
                'class': 'space-y-2'
            }
        ),
        initial='free'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show message type choice for readers
        if 'user_role' in kwargs and kwargs['user_role'] != 'reader':
            self.fields['message_type'].widget = forms.HiddenInput()
            self.fields['message_type'].initial = 'free'


class MessageTemplateForm(forms.ModelForm):
    class Meta:
        model = MessageTemplate
        fields = ['name', 'content', 'message_type']
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Template name'
                }
            ),
            'content': forms.Textarea(
                attrs={
                    'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                    'placeholder': 'Message content',
                    'rows': 6
                }
            ),
            'message_type': forms.RadioSelect(
                attrs={
                    'class': 'space-y-2'
                }
            )
        }
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if MessageTemplate.objects.filter(reader=self.instance.reader, name=name).exists():
            raise forms.ValidationError("Template with this name already exists")
        return name


class ConversationSearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                'class': 'w-full px-3 py-2 bg-black/50 border border-pink-500/20 rounded-lg text-white focus:outline-none focus:ring-2 focus:ring-pink-500',
                'placeholder': 'Search conversations...'
            }
        )
    )
