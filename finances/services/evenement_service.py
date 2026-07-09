# finances/services/evenement_service.py

from django.db import transaction
from ..models import ContributionEvenement


class EvenementService:
    """
    Service responsable de la gestion des contributions aux événements.
    """

    @staticmethod
    def add_contribution(form, evenement, user):
        """
        Ajoute une contribution à un événement de manière propre.

        Retourne un tuple : (success: bool, contribution or None, errors or None)
        """
        if not form.is_valid():
            return False, None, form

        try:
            with transaction.atomic():
                contribution = form.save(commit=False)
                contribution.evenement = evenement
                contribution.created_by = user
                contribution.auteur = user.get_full_name() or user.username
                contribution.save()

            return True, contribution, None

        except Exception as e:
            return False, None, {"error": str(e)}