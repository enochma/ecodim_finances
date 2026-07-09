from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import redirect
from django.contrib import messages

def group_required(*group_names):
    """
    Décorateur pour limiter l'accès à certains groupes.
    Exemple d'utilisation :
        @group_required('tresorier', 'responsable')
    """
    def in_groups(user):
        if user.is_authenticated:
            if bool(user.groups.filter(name__in=group_names)) or user.is_superuser:
                return True
        return False

    def decorator(view_func):
        def _wrapped_view(request, *args, **kwargs):
            if in_groups(request.user):
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, "Vous n'avez pas les droits nécessaires pour accéder à cette page.")
                return redirect('finances:dashboard')
        return _wrapped_view
    return decorator