from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .models import Perfil

# Create your views here.

def cadastro(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        if User.objects.filter(username=username).exists():
            return render(request, 'accounts/cadastro.html', {'erro': 'Esse usuário já existe.'})

        User.objects.create_user(username=username, password=password)
        return redirect('login')

    return render(request, 'accounts/cadastro.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('perfil')

        return render(request, 'accounts/login.html', {'erro': 'Usuário ou senha inválidos.'})

    return render(request, 'accounts/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def perfil(request):
    perfil, criado = Perfil.objects.get_or_create(usuario=request.user)

    if request.method == 'POST':
        perfil.peso = request.POST['peso'] or None
        perfil.altura = request.POST['altura'] or None
        perfil.objetivo = request.POST['objetivo']
        perfil.save()
        return redirect('perfil')

    return render(request, 'accounts/perfil.html', {'perfil': perfil})