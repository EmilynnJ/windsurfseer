from django.urls import path
from . import views

app_name = 'sessions'

urlpatterns = [
    path('', views.SessionListView.as_view(), name='list'),
    path('<uuid:pk>/', views.SessionDetailView.as_view(), name='detail'),
    path('create/', views.SessionCreateView.as_view(), name='create'),
    path('<uuid:pk>/start/', views.start_session, name='start'),
    path('<uuid:pk>/end/', views.end_session, name='end'),
    path('<uuid:pk>/pause/', views.pause_session, name='pause'),
    path('<uuid:pk>/resume/', views.resume_session, name='resume'),
    path('<uuid:pk>/billing-tick/', views.session_billing_tick, name='billing-tick'),
    path('scheduled/', views.ScheduledSessionListView.as_view(), name='scheduled-list'),
    path('scheduled/create/', views.ScheduledSessionCreateView.as_view(), name='scheduled-create'),
    path('scheduled/<uuid:pk>/', views.ScheduledSessionDetailView.as_view(), name='scheduled-detail'),
    path('livestream/', views.LiveStreamListView.as_view(), name='livestream-list'),
    path('livestream/create/', views.LiveStreamCreateView.as_view(), name='livestream-create'),
    path('livestream/<uuid:pk>/', views.LiveStreamDetailView.as_view(), name='livestream-detail'),
    path('livestream/<uuid:pk>/start/', views.LiveStreamStartView.as_view(), name='livestream-start'),
    path('livestream/<uuid:pk>/end/', views.LiveStreamEndView.as_view(), name='livestream-end'),
    path('gifts/', views.GiftListView.as_view(), name='gift-list'),
    path('gifts/send/', views.SendGiftView.as_view(), name='send-gift'),
]
