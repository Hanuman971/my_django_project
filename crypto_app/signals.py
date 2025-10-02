from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile

from crypto_app.models import Profile


from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import CryptoDeposit, INRDeposit, Wallet

# ----------------------------
# INR Deposit signal
# ----------------------------
@receiver(post_save, sender=INRDeposit)
def update_inr_wallet(sender, instance, created, **kwargs):
    """
    Updates user's INR wallet balance when INRDeposit status changes to 'Approved'.
    """
    if not created:  # Only on updates
        old = sender.objects.get(pk=instance.pk)
        if old.status != 'Approved' and instance.status == 'Approved':
            wallet, _ = Wallet.objects.get_or_create(user=instance.user)
            wallet.inr_balance += instance.amount
            wallet.save()


# ----------------------------
# Crypto Deposit signal
# ----------------------------
@receiver(post_save, sender=CryptoDeposit)
def update_crypto_wallet(sender, instance, created, **kwargs):
    """
    Updates user's crypto wallet balance when CryptoDeposit status changes to 'Approved'.
    """
    if not created:  # Only on updates
        old = sender.objects.get(pk=instance.pk)
        if old.status != 'Approved' and instance.status == 'Approved':
            wallet, _ = Wallet.objects.get_or_create(user=instance.user)
            coin = instance.coin.upper()
            if coin == 'BTC':
                wallet.btc_balance += instance.amount
            elif coin == 'ETH':
                wallet.eth_balance += instance.amount
            elif coin == 'USDT':
                wallet.usdt_balance += instance.amount
            elif coin == 'DOGE':
                wallet.doge_balance += instance.amount
            elif coin == 'LTC':
                wallet.ltc_balance += instance.amount
            elif coin == 'XRP':
                wallet.xrp_balance += instance.amount
            wallet.save()

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()