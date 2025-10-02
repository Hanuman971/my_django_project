from django.contrib import admin
from django.contrib import admin
from django.utils.html import format_html
from .models import Profile
from django.contrib import admin
from .models import Wallet, INRDepositRequest, INRWithdrawRequest, CryptoDepositRequest, CryptoWithdrawRequest, CryptoCoin
from .models import AdminBank, BuyUSDTRequest,USDTPrice, CryptoAddress,CryptoDeposit,CryptoWithdraw



admin.site.register(USDTPrice)

@admin.register(AdminBank)
class AdminBankAdmin(admin.ModelAdmin):
    list_display = ('bank_name', 'account_holder_name', 'account_number', 'ifsc_code')

@admin.register(BuyUSDTRequest)
class BuyUSDTRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount_inr', 'usdt_amount', 'transaction_id', 'created_at')
    readonly_fields = ('user', 'amount_inr', 'usdt_amount', 'transaction_id', 'created_at')
    search_fields = ('user__username', 'transaction_id')
    list_filter = ('created_at',)

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ['user', 'inr_balance', 'btc_balance', 'eth_balance', 'ltc_balance', 'usdt_balance', 'doge_balance', 'xrp_balance']

@admin.register(INRDepositRequest)
class INRDepositAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'transaction_id', 'status', 'created_at']
    list_filter = ['status']

@admin.register(INRWithdrawRequest)
class INRWithdrawAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'status', 'created_at']
    list_filter = ['status']

@admin.register(CryptoDepositRequest)
class CryptoDepositAdmin(admin.ModelAdmin):
    list_display = ('user', 'coin', 'amount', 'transaction_id', 'network', 'status', 'created_at')
    search_fields = ('user__username', 'coin', 'transaction_id')
    list_filter = ('coin', 'status')

@admin.register(CryptoWithdrawRequest)
class CryptoWithdrawAdmin(admin.ModelAdmin):
    list_display = ['user', 'coin', 'withdraw_address', 'amount', 'status', 'created_at']
    list_filter = ['coin','status']

@admin.register(CryptoCoin)
class CryptoCoinAdmin(admin.ModelAdmin):
     list_display = ('name', 'symbol', 'address', 'network','price_in_inr')

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'bank_name', 'account_number', 'ifsc_code', 'kyc_status')
    search_fields = ('user__username', 'user__email', 'phone', 'bank_name', 'account_number')
    
    # ✅ if you want some fields readonly in admin
    readonly_fields = ('aadhaar_front', 'aadhaar_back', 'pan', 'bank_statement')

    def get_user_email(self, obj):
        return obj.user.email
    get_user_email.short_description = 'Email'


    # Admin actions to approve/reject KYC
    def approve_kyc(self, request, queryset):
        queryset.update(kyc_status='APPROVED')
    approve_kyc.short_description = "Approve selected KYC"

    def reject_kyc(self, request, queryset):
        queryset.update(kyc_status='REJECTED')
    reject_kyc.short_description = "Reject selected KYC"

    # Display KYC documents as clickable links
    def view_kyc_docs(self, obj):
        docs = ''
        if obj.aadhar_front:
            docs += f'<a href="{obj.aadhar_front.url}" target="_blank">Aadhar Front</a><br>'
        if obj.aadhar_back:
            docs += f'<a href="{obj.aadhar_back.url}" target="_blank">Aadhar Back</a><br>'
        if obj.pan_card:
            docs += f'<a href="{obj.pan_card.url}" target="_blank">PAN Card</a><br>'
        if obj.bank_statement:
            docs += f'<a href="{obj.bank_statement.url}" target="_blank">Bank Statement</a>'
        return format_html(docs or "No documents uploaded")
    view_kyc_docs.short_description = 'KYC Documents'


@admin.register(CryptoAddress)
class CryptoAddressAdmin(admin.ModelAdmin):
    list_display = ('coin', 'network', 'address')

@admin.register(CryptoDeposit)
class CryptoDepositAdmin(admin.ModelAdmin):
    list_display = ('user', 'coin', 'amount', 'transaction_id', 'status', 'created_at')
    list_filter = ('coin', 'status', 'created_at')
    search_fields = ('user__username', 'transaction_id')
@admin.register(CryptoWithdraw)
class CryptoWithdrawAdmin(admin.ModelAdmin):
    list_display = ('user', 'coin', 'amount', 'address', 'status', 'created_at')
    list_filter = ('coin', 'status', 'created_at')
    search_fields = ('user__username', 'address')

