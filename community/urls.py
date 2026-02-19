from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    path('', views.ForumListView.as_view(), name='list'),
    path('<uuid:pk>/', views.ForumDetailView.as_view(), name='detail'),
    path('threads/create/', views.ThreadCreateView.as_view(), name='thread-create'),
    path('threads/<uuid:pk>/', views.ThreadDetailView.as_view(), name='thread-detail'),
    path('threads/<uuid:pk>/reply/', views.ReplyToThreadView.as_view(), name='reply'),
    path('threads/<uuid:pk>/flag/', views.FlagThreadView.as_view(), name='flag-thread'),
    path('posts/<uuid:pk>/flag/', views.FlagPostView.as_view(), name='flag-post'),
    path('subscriptions/', views.SubscriptionListView.as_view(), name='subscriptions'),
    path('moderation/', views.ModerationQueueView.as_view(), name='moderation'),
]
