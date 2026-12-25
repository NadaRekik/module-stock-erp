from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def est_responsable(user):
    """Le « Responsable stock » des BPMN correspond au groupe Administrateur."""
    return user.is_superuser or user.groups.filter(name='Administrateur').exists()


def est_magasinier(user):
    """Le responsable peut aussi faire les tâches du magasinier."""
    return est_responsable(user) or user.groups.filter(name='Magasinier').exists()


def _exiger(test):
    def decorateur(vue):
        @login_required
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if not test(request.user):
                raise PermissionDenied
            return vue(request, *args, **kwargs)
        return enveloppe
    return decorateur


responsable_requis = _exiger(est_responsable)
magasinier_requis = _exiger(est_magasinier)
