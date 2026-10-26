from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import SignInForm, SignUpForm
from .models import User


def home_for(user):
    return 'hours' if user.role == User.Role.BARBER else 'book'


def account(request):
    """Sign in and create account on one page, as in the prototype's account screen."""
    if request.user.is_authenticated:
        return redirect(home_for(request.user))

    sign_in, sign_up = SignInForm(prefix='in', request=request), SignUpForm(prefix='up')
    if request.method == 'POST':
        if 'sign_up' in request.POST:
            sign_up = SignUpForm(request.POST, prefix='up')
            if sign_up.is_valid():
                user = sign_up.save()
                login(request, user)
                return redirect('book')
        else:
            sign_in = SignInForm(request.POST, prefix='in', request=request)
            if sign_in.is_valid():
                login(request, sign_in.user)
                next_url = request.GET.get('next', '')
                if url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
                    return redirect(next_url)
                return redirect(home_for(sign_in.user))

    return render(request, 'accounts/account.html', {'sign_in': sign_in, 'sign_up': sign_up})


@require_POST
def sign_out(request):
    logout(request)
    return redirect('account')
