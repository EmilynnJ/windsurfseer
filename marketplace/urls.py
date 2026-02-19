from django.urls import path
from . import views

app_name = 'marketplace'

urlpatterns = [
    path('', views.ProductListView.as_view(), name='list'),
    path('<uuid:pk>/', views.ProductDetailView.as_view(), name='detail'),
    path('cart/', views.CartView.as_view(), name='cart'),
    path('cart/add/', views.AddToCartView.as_view(), name='add-to-cart'),
    path('cart/remove/<uuid:pk>/', views.RemoveFromCartView.as_view(), name='remove-from-cart'),
    path('checkout/', views.CheckoutView.as_view(), name='checkout'),
    path('orders/', views.OrderListView.as_view(), name='orders'),
    path('orders/<uuid:pk>/', views.OrderDetailView.as_view(), name='order-detail'),
    path('coupons/', views.CouponListView.as_view(), name='coupons'),
    path('digital-downloads/', views.DigitalDownloadListView.as_view(), name='digital-downloads'),
]
