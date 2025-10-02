from django import forms
from .models import Profile
from django.contrib.auth.forms import PasswordChangeForm

class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            'phone',
            'bank_name',
            'account_number',
            'ifsc_code',
            'aadhaar_front',
            'aadhaar_back',
            'pan',
            'bank_statement',
            'kyc_status',
        ]

class TwoFAForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ['two_fa_enabled']
