from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Book


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Enter your address for book collection'}),
        required=True,
        label='Address'
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'address', 'password1', 'password2']


class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['name', 'author', 'category', 'description', 'cover_image', 'owner_email']
