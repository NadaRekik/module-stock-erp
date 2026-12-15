from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ParametreForm
from .models import Parametre


def est_administrateur(user):
    return user.is_superuser or user.groups.filter(name='Administrateur').exists()


@login_required
@user_passes_test(est_administrateur)
def liste_parametres(request):
    return render(request, 'configuration/liste.html',
                  {'parametres': Parametre.objects.order_by('code')})


@login_required
@user_passes_test(est_administrateur)
def modifier_parametre(request, pk):
    parametre = get_object_or_404(Parametre, pk=pk)
    form = ParametreForm(request.POST or None, instance=parametre)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{parametre.code} a été mis à jour.")
        return redirect('configuration:liste')
    return render(request, 'configuration/modifier.html',
                  {'form': form, 'parametre': parametre})