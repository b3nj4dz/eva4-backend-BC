from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import PerfilUsuario


class RegistroForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True, label="Nombres", widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=50, required=True, label="Apellidos", widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(required=True, label="Correo Electrónico Empresa", widget=forms.EmailInput(attrs={'class': 'form-control'}))
    rut = forms.CharField(max_length=12, required=True, label="RUT", widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej. 12345678-9'}))
    telefono = forms.CharField(max_length=20, required=True, label="Teléfono", widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+56 9 1234 5678'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control'})

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Este correo ya está registrado en la plataforma.")
        return email

    def clean_rut(self):
        rut = self.cleaned_data['rut'].replace('.', '').replace('-', '').strip().upper()
        if PerfilUsuario.objects.filter(rut__iexact=rut).exists():
            raise forms.ValidationError("Este RUT ya está registrado en la plataforma.")
        return rut

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            perfil, _ = PerfilUsuario.objects.get_or_create(usuario=user)
            perfil.rut = self.cleaned_data['rut']
            perfil.telefono = self.cleaned_data['telefono']
            perfil.save(update_fields=('rut', 'telefono'))
        return user


class PerfilUsuarioForm(forms.ModelForm):
    first_name = forms.CharField(
        max_length=150,
        label='Nombre',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    last_name = forms.CharField(
        max_length=150,
        label='Apellido',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )

    class Meta:
        model = PerfilUsuario
        fields = ('rut', 'telefono')
        labels = {
            'rut': 'RUT',
            'telefono': 'Teléfono',
        }
        widgets = {
            'rut': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej. 12345678-9',
            }),
            'telefono': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+56 9 1234 5678',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['first_name'].initial = self.instance.usuario.first_name
            self.fields['last_name'].initial = self.instance.usuario.last_name
        self.order_fields(('first_name', 'last_name', 'rut', 'telefono'))

    def clean_rut(self):
        rut = self.cleaned_data['rut'].replace('.', '').replace('-', '').strip().upper()
        duplicados = PerfilUsuario.objects.filter(rut__iexact=rut)
        if self.instance.pk:
            duplicados = duplicados.exclude(pk=self.instance.pk)
        if duplicados.exists():
            raise forms.ValidationError("Este RUT ya está registrado en la plataforma.")
        return rut

    def save(self, commit=True):
        perfil = super().save(commit=False)
        if commit:
            perfil.usuario.first_name = self.cleaned_data['first_name']
            perfil.usuario.last_name = self.cleaned_data['last_name']
            perfil.usuario.save(update_fields=('first_name', 'last_name'))
            perfil.save()
        return perfil


class LoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))