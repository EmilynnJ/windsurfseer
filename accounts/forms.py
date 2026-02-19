from django import forms
from django.contrib.auth import get_user_model
from .models import ReaderProfile, ReaderReview

User = get_user_model()


class ReaderProfileForm(forms.ModelForm):
    class Meta:
        model = ReaderProfile
        fields = [
            'display_name', 'bio', 'specialties', 'experience_years',
            'languages', 'text_rate', 'voice_rate', 'video_rate',
            'timezone', 'verification_documents'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'specialties': forms.CheckboxSelectMultiple(),
            'languages': forms.CheckboxSelectMultiple(),
            'verification_documents': forms.FileInput(attrs={'multiple': True}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['display_name'].required = True
        self.fields['bio'].required = True
        self.fields['specialties'].required = True
        self.fields['experience_years'].required = True
        self.fields['languages'].required = True
        self.fields['text_rate'].required = True
        self.fields['voice_rate'].required = True
        self.fields['video_rate'].required = True
        self.fields['timezone'].required = True
        
        # Add placeholders
        self.fields['display_name'].widget.attrs['placeholder'] = 'How should clients see your name?'
        self.fields['bio'].widget.attrs['placeholder'] = 'Tell clients about yourself and your services...'


class ReaderReviewForm(forms.ModelForm):
    class Meta:
        model = ReaderReview
        fields = ['rating', 'comment', 'is_public']
        widgets = {
            'rating': forms.RadioSelect(choices=[
                (5, '⭐⭐⭐⭐⭐ Excellent'),
                (4, '⭐⭐⭐⭐ Very Good'),
                (3, '⭐⭐⭐ Good'),
                (2, '⭐⭐ Fair'),
                (1, '⭐ Poor'),
            ]),
            'comment': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Share your experience with this reader...'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['rating'].required = True
        self.fields['comment'].required = True


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'phone', 'date_of_birth', 'bio']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'bio': forms.Textarea(attrs={'rows': 3}),
        }


class ProfileImageForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['profile_image']
