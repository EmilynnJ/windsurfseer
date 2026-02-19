from django.urls import path
from . import views

app_name = 'wallet'

urlpatterns = [
    path('', views.WalletDetailView.as_view(), name='detail'),
    path('transactions/', views.WalletLedgerListView.as_view(), name='transactions'),
    path('add-funds/', views.AddFundsView.as_view(), name='add-funds'),
    path('withdraw/', views.WithdrawFundsView.as_view(), name='withdraw'),
    path('payouts/', views.PayoutListView.as_view(), name='payouts'),
]
