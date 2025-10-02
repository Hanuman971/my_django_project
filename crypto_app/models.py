from django.db import models
from django.db import models
from django.contrib.auth.models import User
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import JSONField
from decimal import Decimal 


class Wallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    usdt_balance = models.FloatField(default=0)
    btc_balance = models.FloatField(default=0)
    eth_balance = models.FloatField(default=0)
    ltc_balance = models.FloatField(default=0)
    doge_balance = models.FloatField(default=0)
    xrp_balance = models.FloatField(default=0)
    inr_balance = models.FloatField(default=0)

    def get_balance(self, coin):
        coin = coin.lower()
        return getattr(self, f"{coin}_balance", 0)

    def update_balance(self, coin, amount):
        coin = coin.lower()
        if hasattr(self, f"{coin}_balance"):
            current = getattr(self, f"{coin}_balance")
            setattr(self, f"{coin}_balance", current + amount)
            self.save()

class SpotOrder(models.Model):
    SIDE_CHOICES = [("buy", "Buy"), ("sell", "Sell")]
    STATUS_CHOICES = [("open", "Open"), ("cancelled", "Cancelled"), ("completed", "Completed")]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=10)
    side = models.CharField(max_length=4, choices=SIDE_CHOICES)
    price = models.FloatField()
    pair = models.CharField(max_length=10)
    quantity = models.FloatField()
    filled_quantity = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def remaining_quantity(self) -> Decimal:
        return Decimal(self.quantity) - Decimal(self.filled_quantity)

class CryptoDeposit(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )
    COIN_CHOICES = (
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'USDT'),
        ('DOGE', 'Dogecoin'),
        ('LTC', 'Litecoin'),
        ('XRP', 'XRP'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=10, choices=COIN_CHOICES)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    transaction_id = models.CharField(max_length=100)
    network = models.CharField(max_length=20, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.coin} {self.amount} - {self.status}"

@receiver(post_save, sender=CryptoDeposit)
def update_crypto_wallet(sender, instance, created, **kwargs):
    if not created:
        old = sender.objects.get(pk=instance.pk)
        if old.status != 'Approved' and instance.status == 'Approved':
            wallet, created = Wallet.objects.get_or_create(user=instance.user)
            coin = instance.coin.upper()
            if coin == 'BTC':
                wallet.btc_balance += instance.amount
            elif coin == 'ETH':
                wallet.eth_balance += instance.amount
            elif coin == 'USDT':
                wallet.usdt_balance += instance.amount
            # add other coins as needed
            wallet.save()
class INRDepositRequest(models.Model):
    STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=20, decimal_places=2)
    transaction_id = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return f"{self.user.username} - {self.amount} INR"
    
    def save(self, *args, **kwargs):
        is_approved = False
        if self.pk:  # updating existing deposit
            old = INRDepositRequest.objects.get(pk=self.pk)
            if old.status != 'Approved' and self.status == 'Approved':
                is_approved = True
        else:
            if self.status == 'Approved':
                is_approved = True

        super().save(*args, **kwargs)

        if is_approved:
            wallet, created = Wallet.objects.get_or_create(user=self.user)
            wallet.inr_balance += self.amount
            wallet.save()

# signal for auto-updating wallet
@receiver(post_save, sender=INRDepositRequest)
def update_inr_wallet(sender, instance, created, **kwargs):
    if not created:  # only on updates
        old = sender.objects.get(pk=instance.pk)
        if old.status != 'Approved' and instance.status == 'Approved':
            wallet, created = Wallet.objects.get_or_create(user=instance.user)
            wallet.inr_balance += instance.amount
            wallet.spot_inr_balance += instance.amount 
            wallet.save()
            print(f"Wallet updated: {wallet.user.username}, new INR balance: {wallet.inr_balance}, spot INR: {wallet.spot_inr_balance}")
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone = models.CharField(max_length=15, blank=True, null=True)
    bank_name = models.CharField(max_length=100, blank=True, null=True)  # ✅ Add this
    account_number = models.CharField(max_length=50, blank=True, null=True)
    ifsc_code = models.CharField(max_length=20, blank=True, null=True)

    aadhaar_front = models.FileField(upload_to='kyc_docs/', blank=True, null=True)
    aadhaar_back = models.FileField(upload_to='kyc_docs/', blank=True, null=True)
    pan = models.FileField(upload_to='kyc_docs/', blank=True, null=True)
    bank_statement = models.FileField(upload_to='kyc_docs/', blank=True, null=True)

    KYC_STATUS = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    kyc_status = models.CharField(max_length=20, choices=KYC_STATUS, default='PENDING')
    two_fa_enabled = models.BooleanField(default=False)

    def __str__(self):
        return self.user.username
    
ORDER_STATUS = [
    ('Open', 'Open'),
    ('Filled', 'Filled'),
    ('Cancelled', 'Cancelled'),
]

SIDE_CHOICES = [
    ('buy', 'Buy'),
    ('sell', 'Sell'),
]





# INR Withdrawal Request
class INRWithdrawalRequest(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"INR Withdrawal {self.user.username} - {self.status}"


# Crypto Deposit Request
class CryptoDepositRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=5, choices=[
        ('BTC', 'Bitcoin'), ('ETH', 'Ethereum'),
        ('LTC', 'Litecoin'), ('USDT', 'Tether'),
        ('DOGE', 'Doge'), ('XRP', 'Ripple')
    ])
    address = models.CharField(max_length=200)         # ✅ must exist
    network = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    transaction_id = models.CharField(max_length=200)  # ✅ must exist
    status = models.CharField(max_length=10, choices=[('PENDING','Pending'), ('APPROVED','Approved'), ('REJECTED','Rejected')], default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

# Crypto Withdrawal Request
class CryptoWithdrawalRequest(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=10)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    to_address = models.CharField(max_length=200)
    network = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Crypto Withdrawal {self.coin} {self.user.username} - {self.status}"


ORDER_TYPE = [
    ('MARKET', 'Market'),
    ('LIMIT', 'Limit')
]

User = get_user_model()

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, default=1)  # assume user id=1 is admin
    coin = models.CharField(max_length=10)
    type = models.CharField(max_length=4, choices=[('buy', 'Buy'), ('sell', 'Sell')])
    quantity = models.DecimalField(max_digits=20, decimal_places=8, default=0)
    price = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    status = models.CharField(max_length=10, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

class Trade(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    buy_order = models.ForeignKey(Order, related_name='buy_trades', on_delete=models.CASCADE)
    sell_order = models.ForeignKey(Order, related_name='sell_trades', on_delete=models.CASCADE)
    pair = models.CharField(max_length=20)
    price = models.FloatField()
    amount = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)


    

class INRWithdrawRequest(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected')
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.amount} INR"
    

# Admin adds coin addresses
# crypto_app/models.py
class CryptoCoin(models.Model):
    name = models.CharField(max_length=50)
    symbol = models.CharField(max_length=10)  # BTC, ETH, etc.
    address = models.CharField(max_length=255)
    network = models.CharField(max_length=50)
    price_in_inr = models.DecimalField(max_digits=20, decimal_places=2)

    def __str__(self):
        return self.name
class CryptoWithdrawRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=5, choices=[
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('LTC', 'Litecoin'),
        ('USDT', 'Tether'),
        ('DOGE', 'Dogecoin'),
        ('XRP', 'Ripple')
    ])
    withdraw_address = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    status = models.CharField(max_length=10, choices=[
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected')
    ], default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.coin} - {self.amount}"

# Admin Bank Details
class AdminBank(models.Model):
    bank_name = models.CharField(max_length=100)
    account_holder_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    ifsc_code = models.CharField(max_length=20)

    def __str__(self):
        return f"{self.bank_name} - {self.account_number}"

# User Buy USDT Request
class BuyUSDTRequest(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount_inr = models.DecimalField(max_digits=12, decimal_places=2)
    usdt_amount = models.DecimalField(max_digits=20, decimal_places=6) 
    transaction_id = models.CharField(max_length=100)
    status = models.CharField(
        max_length=20,
        choices=[("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")],
        default="pending"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - INR {self.amount_inr} → USDT {self.usdt_amount}"
    
class USDTPrice(models.Model):
    price = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.price}"
    
class CryptoAddress(models.Model):
    COIN_CHOICES = (
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'Tether'),
        ('DOGE', 'DogeCoin'),
        ('LTC', 'Litecoin'),
        ('XRP', 'Ripple'),
    )
    coin = models.CharField(max_length=10, choices=COIN_CHOICES, unique=True)
    address = models.CharField(max_length=200)
    network = models.CharField(max_length=50)  # e.g., ERC20, TRC20, BTC network

class CryptoDeposit(models.Model):
    COIN_CHOICES = (
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'Tether'),
        ('DOGE', 'DogeCoin'),
        ('LTC', 'Litecoin'),
        ('XRP', 'Ripple'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=10, choices=COIN_CHOICES)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    network = models.CharField(max_length=20, blank=True, null=True)
    transaction_id = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='Pending')  # Pending, Completed, Rejected

    def __str__(self):
        return f"{self.user.username} - {self.coin} - {self.amount}"
    
    def save(self, *args, **kwargs):
        is_approved = False
        if self.pk:  # if updating an existing deposit
            old = CryptoDeposit.objects.get(pk=self.pk)
            if old.status != 'Approved' and self.status == 'Approved':
                is_approved = True
        else:
            if self.status == 'Approved':
                is_approved = True

        super().save(*args, **kwargs)

        if is_approved:
            wallet, created = Wallet.objects.get_or_create(user=self.user)
            if self.coin.upper() == 'BTC':
                wallet.btc_balance += self.amount
            elif self.coin.upper() == 'ETH':
                wallet.eth_balance += self.amount
            elif self.coin.upper() == 'USDT':
                wallet.usdt_balance += self.amount
            # add other coins similarly
            wallet.save()
    
class CryptoWithdraw(models.Model):
    COIN_CHOICES = (
        ('BTC', 'Bitcoin'),
        ('ETH', 'Ethereum'),
        ('USDT', 'Tether'),
        ('DOGE', 'DogeCoin'),
        ('LTC', 'Litecoin'),
        ('XRP', 'Ripple'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    coin = models.CharField(max_length=10, choices=COIN_CHOICES)
    amount = models.DecimalField(max_digits=20, decimal_places=8)
    address = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='Pending')  # Pending, Completed, Rejected

    def __str__(self):
        return f"{self.user.username} - {self.coin} - {self.amount}"