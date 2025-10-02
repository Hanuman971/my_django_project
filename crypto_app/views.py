from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib import messages
from .forms import ProfileForm, TwoFAForm, PasswordChangeForm
from .models import Profile, Order, Wallet,CryptoCoin, Trade, INRDepositRequest,INRWithdrawRequest, INRWithdrawalRequest, CryptoDepositRequest, CryptoWithdrawalRequest,CryptoAddress,CryptoDeposit,CryptoWithdraw
from django.http import JsonResponse
from django.db import models
import json
from .models import AdminBank, BuyUSDTRequest, USDTPrice
from decimal import Decimal
from django.http import HttpResponse
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import SpotOrder, Wallet
from django.db.models import Max, Min
from decimal import Decimal


def home(request):
    return render(request, 'index.html')

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to CryptoX')
            return redirect('home')
        else:
            for error in form.errors.values():
                messages.error(request, error)
    return render(request, 'index.html')
@csrf_exempt
def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'index.html')

@login_required
def dashboard_view(request):
    return render(request, 'index.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('home')

@login_required
def profile_view(request):
    # Automatically create a profile if it doesn’t exist
    profile, created = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        # Update User fields
        request.user.first_name = request.POST.get("first_name")
        request.user.last_name = request.POST.get("last_name")
        request.user.email = request.POST.get("email")
        request.user.save()

        # Update Profile fields
        profile.phone = request.POST.get("phone")
        profile.bank_name = request.POST.get("bank_name")  # ✅ save bank name
        profile.account_number = request.POST.get("account_number")
        profile.ifsc_code = request.POST.get("ifsc_code")

        # Handle file uploads (only replace if uploaded)
        if "aadhaar_front" in request.FILES:
            profile.aadhaar_front = request.FILES["aadhaar_front"]
        if "aadhaar_back" in request.FILES:
            profile.aadhaar_back = request.FILES["aadhaar_back"]
        if "pan" in request.FILES:
            profile.pan = request.FILES["pan"]
        if "bank_statement" in request.FILES:
            profile.bank_statement = request.FILES["bank_statement"]

        profile.save()

        return redirect("profile")  # Refresh page so changes appear instantly

    return render(request, "profile.html", {"profile": profile})


@login_required
def deposit_view(request):
    if request.user.profile.kyc_status != 'APPROVED':
        messages.error(request, 'You cannot deposit until your KYC is approved.')
        return redirect('profile')
    # deposit logic

@login_required
def trade_view(request):
    if request.user.profile.kyc_status != 'APPROVED':
        messages.error(request, 'You cannot trade until your KYC is approved.')
        return redirect('profile')

def settle_trade(order, opp_order, qty, price):
    buyer = order.user if order.side == 'buy' else opp_order.user
    seller = opp_order.user if order.side == 'buy' else order.user
    coin = order.coin.lower()

    qty = Decimal(qty)
    price = Decimal(price)
    total_cost = qty * price

    buyer_wallet = Wallet.objects.get(user=buyer)
    seller_wallet = Wallet.objects.get(user=seller)

    with transaction.atomic():
        # Convert wallet balances to Decimal
        buyer_wallet.inr_balance = Decimal(buyer_wallet.inr_balance)
        seller_wallet.inr_balance = Decimal(seller_wallet.inr_balance)
        buyer_coin_balance = Decimal(getattr(buyer_wallet, f"{coin}_balance"))
        seller_coin_balance = Decimal(getattr(seller_wallet, f"{coin}_balance"))

        # Buyer pays INR, receives crypto
        buyer_wallet.inr_balance -= total_cost
        setattr(buyer_wallet, f"{coin}_balance", buyer_coin_balance + qty)

        # Seller gives crypto, receives INR
        setattr(seller_wallet, f"{coin}_balance", seller_coin_balance - qty)
        seller_wallet.inr_balance += total_cost

        buyer_wallet.save()
        seller_wallet.save()


def match_orders(new_order):
    if new_order.side == 'buy':
        opposite_orders = SpotOrder.objects.filter(
            side='sell', coin=new_order.coin, price__lte=new_order.price, status='open'
        ).order_by('price', 'created_at')
    else:
        opposite_orders = SpotOrder.objects.filter(
            side='buy', coin=new_order.coin, price__gte=new_order.price, status='open'
        ).order_by('-price', 'created_at')

    for opp_order in opposite_orders:
        if new_order.remaining_quantity <= 0:
            break

        trade_qty = min(new_order.remaining_quantity, opp_order.remaining_quantity)
        trade_price = opp_order.price  # taker matches at maker’s price

        with transaction.atomic():
            new_order.filled_quantity += Decimal(trade_qty)
            opp_order.filled_quantity += Decimal(trade_qty)

            new_order.status = "filled" if new_order.remaining_quantity == 0 else "partial"
            opp_order.status = "filled" if opp_order.remaining_quantity == 0 else "partial"

            new_order.save()
            opp_order.save()

            settle_trade(new_order, opp_order, trade_qty, trade_price)



@login_required
def spot_trading_view(request, coin=None):

    user = request.user
    wallet, _ = Wallet.objects.get_or_create(user=user)

    

    user_orders = SpotOrder.objects.filter(user=request.user)
    if coin:
        # filter orders for this coin
        open_orders = SpotOrder.objects.filter(user=request.user, coin=coin)
    else:
        open_orders = SpotOrder.objects.filter(user=request.user)

    if request.method == "POST":
        coin = request.POST.get("coin",coin)
        side = request.POST.get("side")
        price = Decimal(request.POST.get("price", "0"))
        quantity = Decimal(request.POST.get("quantity", "0"))
        total = price * quantity

        if quantity <= 0 or price <= 0:
            messages.error(request, "Invalid price or quantity.")
            return redirect("spot")

        total = price * quantity

        if side == "buy":
            if wallet.inr_balance < total:
                messages.error(request, "Insufficient INR balance.")
                return redirect("spot")
        elif side == "sell":
            if getattr(wallet, f"{coin.lower()}_balance", 0) < quantity:
                messages.error(request, f"Insufficient {coin} balance.")
                return redirect("spot")
        else:
            messages.error(request, "Invalid order side.")
            return redirect("spot")

        new_order = SpotOrder.objects.create(
            user=user, coin=coin, side=side, price=price, quantity=quantity, status="open"
        )

        match_orders(new_order)  # ⚡ call matching engine

        messages.success(request, f"{side.upper()} order placed successfully!")
        return redirect("spot")

    open_orders = SpotOrder.objects.filter(user=user,coin=coin, status="open").order_by("-created_at")
    order_history = SpotOrder.objects.filter(user=user,coin=coin).exclude(status="open").order_by("-created_at")
    buy_orders = SpotOrder.objects.filter(coin=coin,side="buy", status="open").order_by("-price")
    sell_orders = SpotOrder.objects.filter(coin=coin,side="sell", status="open").order_by("price")

    return render(request, "crypto_app/spot_trading.html", {
        "wallet": wallet,
        "coin": coin,
        "user_orders": user_orders,
        "open_orders": open_orders,
        "order_history": order_history,
        "buy_orders": buy_orders,
        "sell_orders": sell_orders,
    })

@login_required
@login_required
def cancel_order(request, id):  # <-- must match URL param name
    order = get_object_or_404(SpotOrder, id=id, user=request.user)
    
    if order.status == 'open':
        order.status = 'cancelled'
        order.save()
    
    # Redirect back to the spot trading page (optionally pass coin)
    return redirect('spot') 


def wallet_view(request):
    wallet = Wallet.objects.get(user=request.user)
    
    # Admin bank
    admin_bank = AdminBank.objects.first()
    inr_deposits = INRDepositRequest.objects.filter(user=request.user).order_by("-created_at")
    inr_withdraws = INRWithdrawRequest.objects.filter(user=request.user).order_by("-created_at")
    crypto_deposits = CryptoDeposit.objects.filter(user=request.user).order_by("-created_at")
    crypto_withdraws = CryptoWithdraw.objects.filter(user=request.user).order_by("-created_at")
    addresses = CryptoAddress.objects.all()
    addresses = {
        "BTC": {"address": "your-btc-address", "network": "BTC"},
        "ETH": {"address": "your-eth-address", "network": "ERC20"},
        "USDT": {"address": "your-usdt-address", "network": "TRC20"},
        "LTC": {"address": "your-ltc-address", "network": "LTC"},
        "DOGE": {"address": "your-doge-address", "network": "DOGE"},
        "XRP": {"address": "your-xrp-address", "network": "XRP"},
    }
    # Convert QuerySet into a plain dictionary
    crypto_addresses_qs = CryptoAddress.objects.all()
    crypto_addresses = {
        addr.coin: {
            "address": addr.address,
            "network": addr.network,
        }
        for addr in crypto_addresses_qs
    }

    context = {
        "wallet": wallet,
        "admin_bank": AdminBank.objects.first(),
        'crypto_addresses': crypto_addresses,
        "inr_deposits": inr_deposits,
        "inr_withdraws": inr_withdraws,
        "crypto_deposits": crypto_deposits,
        "crypto_withdraws": crypto_withdraws,
    }

    return render(request, 'wallet.html', context)



@login_required
def inr_withdraw_request(request):
    if request.method == "POST":
        amount = request.POST.get("amount")
        INRWithdrawalRequest.objects.create(user=request.user, amount=amount)
        return redirect("wallet")
    return render(request, "inr_withdraw.html")

@login_required
def crypto_deposit_request(request, coin):
    if request.method == "POST":
        amount = request.POST.get("amount")
        tx_hash = request.POST.get("tx_hash")
        network = request.POST.get("network")
        CryptoDepositRequest.objects.create(user=request.user, coin=coin, amount=amount, tx_hash=tx_hash, network=network)
        return redirect("wallet")
    return render(request, "crypto_deposit.html", {"coin": coin})

@login_required
def crypto_withdraw_request(request, coin):
    if request.method == "POST":
        amount = request.POST.get("amount")
        to_address = request.POST.get("to_address")
        network = request.POST.get("network")
        CryptoWithdrawalRequest.objects.create(user=request.user, coin=coin, amount=amount, to_address=to_address, network=network)
        return redirect("wallet")
    return render(request, "crypto_withdraw.html", {"coin": coin})

@login_required
def inr_deposit_request_view(request):
    if request.method == "POST":
        amount = request.POST.get("amount")
        transaction_id = request.POST.get("transaction_id")

        # Save request to database
        INRDepositRequest.objects.create(
            user=request.user,
            amount=amount,
            transaction_id=transaction_id,
            status="PENDING"
        )
        return redirect('wallet')
    else:
        return HttpResponse("Invalid request", status=400)

@login_required
def inr_withdraw_view(request):
    if request.method == "POST":
        amount = Decimal(request.POST.get("amount", "0"))
        wallet = Wallet.objects.get(user=request.user)
        # Convert wallet balance to Decimal
        wallet.inr_balance = Decimal(wallet.inr_balance)

        if amount <= 0:
            messages.error(request, "Invalid withdrawal amount.")
            return redirect("wallet")

        if wallet.inr_balance < amount:
            messages.error(request, "Insufficient balance.")
            return redirect("wallet")

        with transaction.atomic():
            # Deduct from wallet balance
            wallet.inr_balance -= amount
            wallet.save()

            # Create withdrawal request
            INRWithdrawRequest.objects.create(
                user=request.user,
                amount=amount,
                status="Pending"
            )

        messages.success(request, f"Withdrawal request of ₹{amount} submitted.")
        return redirect("wallet")

    return redirect("wallet")
def our_fee_view(request):
    return render(request, 'our_fee.html')



@login_required
def buy_usdt_view(request):
    admin_bank = AdminBank.objects.last()
    usdt_price_obj = USDTPrice.objects.last()
    usdt_price = Decimal(usdt_price_obj.price) if usdt_price_obj else Decimal("0")

    if request.method == "POST":
        amount_inr = Decimal(request.POST.get("amount_inr", "0"))
        usdt_amount = request.POST.get("usdt_amount")
        transaction_id = request.POST.get("transaction_id")

        usdt_amount = Decimal("0")
        if usdt_price > 0:
            usdt_amount = amount_inr / usdt_price

        BuyUSDTRequest.objects.create(
            user=request.user,
            amount_inr=amount_inr,
            usdt_amount=usdt_amount,
            transaction_id=transaction_id,
            status='Pending'
        )
        return redirect('buy-usdt')
    buy_requests = BuyUSDTRequest.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "buy_usdt.html", {"admin_bank": admin_bank,
        "usdt_price": usdt_price, "buy_requests": buy_requests
    })

@login_required
def crypto_deposit(request, coin):
    if request.method == 'POST' and coin in ['BTC','ETH','USDT','DOGE','LTC','XRP']:
        amount = request.POST.get('amount')
        tx_id = request.POST.get('transaction_id')
        network = request.POST.get('network')
        CryptoDeposit.objects.create(
            user=request.user,
            coin=coin,
            amount=amount,
            transaction_id=tx_id,
            network=network
        )
        messages.success(request, f"{coin} deposit request submitted successfully!")
        return redirect('wallet')

    return HttpResponse("Invalid request", status=400)

@login_required
def crypto_withdraw(request, coin):
    # Only allow valid coins
    if coin not in ['BTC', 'ETH', 'USDT', 'DOGE', 'LTC', 'XRP']:
        return HttpResponse("Invalid coin", status=400)

    if request.method == 'POST':
        amount = request.POST.get('amount')
        address = request.POST.get('address')

        # Save the withdrawal request to database
        CryptoWithdraw.objects.create(
            user=request.user,
            coin=coin,
            amount=amount,
            address=address
        )

        # Redirect back to wallet page
        return redirect('wallet')

    return HttpResponse("Invalid request", status=400)
