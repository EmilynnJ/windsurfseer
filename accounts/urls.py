from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('profile/', views.UserProfileView.as_view(), name='profile'),
    path('readers/', views.ReaderListView.as_view(), name='reader-list'),
    path('readers/<uuid:pk>/', views.ReaderDetailView.as_view(), name='reader-detail'),
    path('readers/<uuid:pk>/reviews/', views.ReaderReviewView.as_view(), name='reader-reviews'),
    path('become-reader/', views.BecomeReaderView.as_view(), name='become-reader'),
    path('reader-application/', views.ReaderApplicationView.as_view(), name='reader-application'),
]
