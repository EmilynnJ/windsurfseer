from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.http import JsonResponse, HttpResponseBadRequest
from django.urls import reverse_lazy
from django.db.models import Avg, Count
from django.conf import settings
from django.contrib.auth import login, logout
import requests
from jose import jwt
from .models import User, ReaderProfile, ReaderReview
from .forms import ReaderProfileForm, ReaderReviewForm


def auth0_login(request):
    """Redirect user to Auth0 for authentication"""
    auth0_domain = settings.AUTH0_DOMAIN
    auth0_client_id = settings.AUTH0_CLIENT_ID
    callback_url = settings.AUTH0_CALLBACK_URL
    
    auth_url = (
        f"https://{auth0_domain}/authorize?"
        f"response_type=code&"
        f"client_id={auth0_client_id}&"
        f"redirect_uri={callback_url}&"
        f"scope=openid profile email&"
        f"state={request.GET.get('state', '')}"
    )
    
    return redirect(auth_url)


def auth0_callback(request):
    """Handle Auth0 callback"""
    code = request.GET.get('code')
    state = request.GET.get('state')
    
    if not code:
        return HttpResponseBadRequest("Authorization code not found")
    
    # Exchange code for tokens
    token_url = f"https://{settings.AUTH0_DOMAIN}/oauth/token"
    token_data = {
        'grant_type': 'authorization_code',
        'client_id': settings.AUTH0_CLIENT_ID,
        'client_secret': settings.AUTH0_CLIENT_SECRET,
        'code': code,
        'redirect_uri': settings.AUTH0_CALLBACK_URL,
    }
    
    try:
        token_response = requests.post(token_url, json=token_data)
        token_response.raise_for_status()
        tokens = token_response.json()
        
        # Get user info
        access_token = tokens['access_token']
        user_info_url = f"https://{settings.AUTH0_DOMAIN}/userinfo"
        headers = {'Authorization': f'Bearer {access_token}'}
        
        user_info_response = requests.get(user_info_url, headers=headers)
        user_info_response.raise_for_status()
        user_info = user_info_response.json()
        
        # Get or create user
        email = user_info['email']
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'first_name': user_info.get('given_name', ''),
                'last_name': user_info.get('family_name', ''),
                'is_verified': user_info.get('email_verified', False),
            }
        )
        
        # Update user info if needed
        if not created:
            user.first_name = user_info.get('given_name', user.first_name)
            user.last_name = user_info.get('family_name', user.last_name)
            user.is_verified = user_info.get('email_verified', user.is_verified)
            user.save()
        
        # Log in user
        login(request, user)
        
        # Redirect to intended page or home
        next_url = request.GET.get('next', settings.AUTH0_LOGOUT_URL)
        return redirect(next_url)
        
    except requests.RequestException as e:
        return HttpResponseBadRequest(f"Authentication failed: {str(e)}")


def auth0_logout(request):
    """Logout user and redirect to Auth0 logout"""
    logout(request)
    
    auth0_domain = settings.AUTH0_DOMAIN
    auth0_client_id = settings.AUTH0_CLIENT_ID
    return_to = settings.AUTH0_LOGOUT_URL
    
    logout_url = (
        f"https://{auth0_domain}/v2/logout?"
        f"client_id={auth0_client_id}&"
        f"returnTo={return_to}"
    )
    
    return redirect(logout_url)


class UserProfileView(LoginRequiredMixin, DetailView):
    model = User
    template_name = 'accounts/profile.html'
    context_object_name = 'user'
    
    def get_object(self):
        return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.role == 'reader':
            try:
                context['reader_profile'] = self.request.user.reader_profile
            except ReaderProfile.DoesNotExist:
                context['reader_profile'] = None
        return context


class ReaderListView(ListView):
    model = ReaderProfile
    template_name = 'accounts/reader_list.html'
    context_object_name = 'readers'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = ReaderProfile.objects.filter(
            status='approved',
            is_available=True
        ).select_related('user').annotate(
            avg_rating=Avg('reviews__rating'),
            review_count=Count('reviews')
        )
        
        # Filter by specialty
        specialty = self.request.GET.get('specialty')
        if specialty:
            queryset = queryset.filter(specialties__contains=[specialty])
        
        # Filter by minimum rating
        min_rating = self.request.GET.get('min_rating')
        if min_rating:
            queryset = queryset.filter(avg_rating__gte=float(min_rating))
        
        return queryset


class ReaderDetailView(DetailView):
    model = ReaderProfile
    template_name = 'accounts/reader_detail.html'
    context_object_name = 'reader'
    
    def get_queryset(self):
        return ReaderProfile.objects.select_related('user').prefetch_related(
            'reviews', 'availability_slots'
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        reader = self.get_object()
        
        # Get reviews
        context['reviews'] = reader.reviews.filter(is_public=True).order_by('-created_at')[:10]
        
        # Get availability
        context['availability'] = reader.availability_slots.filter(is_available=True)
        
        return context


class ReaderReviewView(LoginRequiredMixin, CreateView):
    model = ReaderReview
    form_class = ReaderReviewForm
    template_name = 'accounts/review_form.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reader'] = get_object_or_404(ReaderProfile, pk=self.kwargs['pk'])
        return context
    
    def form_valid(self, form):
        form.instance.client = self.request.user
        form.instance.reader = get_object_or_404(ReaderProfile, pk=self.kwargs['pk'])
        
        # Check if user has had a session with this reader
        # This would need to be implemented based on session logic
        # For now, we'll allow any user to review
        
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('accounts:reader-detail', kwargs={'pk': self.kwargs['pk']})


class BecomeReaderView(LoginRequiredMixin, CreateView):
    model = ReaderProfile
    form_class = ReaderProfileForm
    template_name = 'accounts/become_reader.html'
    success_url = reverse_lazy('accounts:profile')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.status = 'pending'
        
        # Update user role
        self.request.user.role = 'reader'
        self.request.user.save()
        
        return super().form_valid(form)


class ReaderApplicationView(LoginRequiredMixin, UpdateView):
    model = ReaderProfile
    form_class = ReaderProfileForm
    template_name = 'accounts/reader_application.html'
    
    def get_object(self):
        try:
            return self.request.user.reader_profile
        except ReaderProfile.DoesNotExist:
            return None
    
    def form_valid(self, form):
        form.instance.status = 'pending'
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('accounts:profile')


@login_required
def reader_search(request):
    query = request.GET.get('q', '')
    readers = ReaderProfile.objects.filter(
        status='approved',
        is_available=True
    ).filter(
        user__first_name__icontains=query
    ).filter(
        user__last_name__icontains=query
    ).filter(
        display_name__icontains=query
    ).filter(
        bio__icontains=query
    ).distinct()
    
    data = []
    for reader in readers:
        data.append({
            'id': str(reader.id),
            'name': reader.display_name,
            'bio': reader.bio[:100] + '...' if len(reader.bio) > 100 else reader.bio,
            'text_rate': str(reader.text_rate),
            'voice_rate': str(reader.voice_rate),
            'video_rate': str(reader.video_rate),
            'specialties': reader.specialties,
            'rating': reader.average_rating,
            'image': reader.user.profile_image.url if reader.user.profile_image else None,
        })
    
    return JsonResponse({'readers': data})
