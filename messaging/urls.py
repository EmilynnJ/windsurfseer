from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.ConversationListView.as_view(), name='list'),
    path('<uuid:pk>/', views.ConversationDetailView.as_view(), name='detail'),
    path('create/', views.ConversationCreateView.as_view(), name='create'),
    path('<uuid:pk>/send/', views.SendMessageView.as_view(), name='send-message'),
    path('<uuid:pk>/mark-read/', views.MarkConversationReadView.as_view(), name='mark-read'),
    path('templates/', views.MessageTemplateListView.as_view(), name='templates'),
    path('templates/create/', views.MessageTemplateCreateView.as_view(), name='template-create'),
]
