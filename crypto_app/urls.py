from django.urls import path
from . import views

urlpatterns = [
    path('spot/', views.spot_trading_view, name='spot'),
    path("wallet/", views.wallet_view, name="wallet"),
    path("spot/<str:coin>/", views.spot_trading_view, name="spot"),
    path("spot/cancel/<int:id>/", views.cancel_order, name="cancel_order"),

    # INR Requests
    path('wallet/', views.wallet_view, name='wallet'),
    path('inr/deposit/', views.inr_deposit_request_view, name='inr_deposit_request'),
    path('inr/withdraw/', views.inr_withdraw_view, name='inr_withdraw'),
    path('our-fee/', views.our_fee_view, name='our_fee'),
    path('buy-usdt/', views.buy_usdt_view, name='buy-usdt'),
    path("wallet/crypto/deposit/<str:coin>/", views.crypto_deposit, name="crypto_deposit"),

    path('<str:coin>/withdraw/', views.crypto_withdraw, name='crypto_withdraw'),

    # Crypto Requests
    path("wallet/crypto/deposit/<str:coin>/", views.crypto_deposit_request, name="crypto_deposit"),
    path("wallet/crypto/withdraw/<str:coin>/", views.crypto_withdraw_request, name="crypto_withdraw"),
]
