"""
URL configuration for soulseer project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView
from accounts.views import auth0_callback, auth0_login, auth0_logout

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Auth0 authentication
    path('login/', auth0_login, name='auth0_login'),
    path('logout/', auth0_logout, name='auth0_logout'),
    path('callback/auth0/', auth0_callback, name='auth0_callback'),
    
    # Stripe webhooks
    path('api/stripe/webhook/', 'wallet.views.stripe_webhook', name='stripe-webhook'),
    
    # API routes
    path('api/auth/', include('accounts.urls')),
    path('api/wallet/', include('wallet.urls')),
    path('api/sessions/', include('sessions.urls')),
    path('api/messaging/', include('messaging.urls')),
    path('api/marketplace/', include('marketplace.urls')),
    path('api/community/', include('community.urls')),
    
    # Main app routes (will be expanded later)
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('readers/', TemplateView.as_view(template_name='readers.html'), name='readers'),
    path('about/', TemplateView.as_view(template_name='about.html'), name='about'),
    path('live/', TemplateView.as_view(template_name='live.html'), name='live'),
    path('shop/', TemplateView.as_view(template_name='shop.html'), name='shop'),
    path('community/', TemplateView.as_view(template_name='community.html'), name='community'),
    path('messages/', TemplateView.as_view(template_name='messages.html'), name='messages'),
    path('dashboard/', TemplateView.as_view(template_name='dashboard.html'), name='dashboard'),
    path('help/', TemplateView.as_view(template_name='help.html'), name='help'),
    path('profile/', TemplateView.as_view(template_name='profile.html'), name='profile'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
