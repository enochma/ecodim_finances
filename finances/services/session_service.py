# finances/services/session_service.py

from django.db import transaction
from ..models import MouvementCaisseGenerale


class SessionService:
    """
    Service responsable de la création des sessions du dimanche
    et des mouvements associés en Caisse Générale.
    """

    @staticmethod
    def create_session(form, formset, user):
        """
        Crée une SessionDimanche + ses Offrandes Moniteurs
        + les Mouvements en Caisse Générale de façon atomique.

        Retourne un tuple : (success: bool, result, errors)
        """
        if not form.is_valid() or not formset.is_valid():
            return False, None, {"form": form, "formset": formset}

        try:
            with transaction.atomic():
                # 1. Sauvegarde de la session
                session = form.save(commit=False)
                session.created_by = user
                session.save()

                # 2. Sauvegarde du formset
                formset.instance = session
                formset.save()

                # 3. Création automatique des mouvements en Caisse Générale
                SessionService._create_caisse_generale_movements(session, user)

            return True, session, None

        except Exception as e:
            return False, None, {"error": str(e)}

    @staticmethod
    def _create_caisse_generale_movements(session, user):
        """Crée les mouvements en Caisse Générale liés à la session"""
        # Transfert des classes
        if session.montant_transfere_caisse_generale > 0:
            MouvementCaisseGenerale.objects.create(
                date=session.date,
                type_mouvement='entree',
                montant=session.montant_transfere_caisse_generale,
                motif=f"Transfert offrandes classes - {session.date.strftime('%d/%m/%Y')}",
                source_detail=f"Session du {session.date.strftime('%d/%m/%Y')}",
                auteur=user.get_full_name() or user.username,
                created_by=user
            )

        # Offrandes des moniteurs
        for offre in session.offrandes_moniteurs.all():
            if offre.montant > 0:
                MouvementCaisseGenerale.objects.create(
                    date=session.date,
                    type_mouvement='entree',
                    montant=offre.montant,
                    motif=f"Offrande Moniteur - {offre.moniteur}",
                    source_detail=f"Session du {session.date.strftime('%d/%m/%Y')}",
                    auteur=user.get_full_name() or user.username,
                    created_by=user
                )