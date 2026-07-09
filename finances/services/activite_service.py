# finances/services/activite_service.py

from django.db import transaction
from ..models import TransactionActivite


class ActiviteService:
    """
    Service responsable de la gestion des transactions liées aux activités.
    """

    @staticmethod
    def add_transaction(form, activite, user):
        """
        Ajoute une transaction (entrée ou sortie) à une activité.

        Retourne un tuple : (success: bool, transaction or None, errors or None)
        """
        if not form.is_valid():
            return False, None, form

        try:
            with transaction.atomic():
                transaction_obj = form.save(commit=False)
                transaction_obj.activite = activite
                transaction_obj.created_by = user
                transaction_obj.auteur = user.get_full_name() or user.username
                transaction_obj.save()

            return True, transaction_obj, None

        except Exception as e:
            return False, None, {"error": str(e)}