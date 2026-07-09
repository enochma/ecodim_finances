# finances/services/dashboard_service.py

from django.db.models import Sum, Count
from datetime import date
from ..models import (
    MouvementCaisseGenerale,
    Activite,
    Evenement,
    TransactionActivite,
    ContributionEvenement,
    SessionDimanche,
)


class DashboardService:

    @staticmethod
    def get_dashboard_data():
        today = date.today()
        first_day_of_month = today.replace(day=1)

        # === Caisse Générale ===
        entrees = MouvementCaisseGenerale.objects.filter(type_mouvement='entree')
        sorties = MouvementCaisseGenerale.objects.filter(type_mouvement='sortie')

        total_entrees = entrees.aggregate(total=Sum('montant'))['total'] or 0
        total_sorties = sorties.aggregate(total=Sum('montant'))['total'] or 0

        solde_caisse_generale = total_entrees - total_sorties
        entrees_aujourdhui = entrees.filter(date=today).aggregate(total=Sum('montant'))['total'] or 0
        sorties_aujourdhui = sorties.filter(date=today).aggregate(total=Sum('montant'))['total'] or 0
        entrees_mois = entrees.filter(date__gte=first_day_of_month).aggregate(total=Sum('montant'))['total'] or 0
        sorties_mois = sorties.filter(date__gte=first_day_of_month).aggregate(total=Sum('montant'))['total'] or 0

        # === Statistiques générales ===
        nombre_activites = Activite.objects.filter(actif=True).count()
        nombre_evenements = Evenement.objects.count()
        total_sessions = SessionDimanche.objects.count()
        total_transactions = TransactionActivite.objects.count()
        total_contributions = ContributionEvenement.objects.count()

        # === Dernières activités ===
        derniere_transaction = TransactionActivite.objects.select_related('activite').order_by('-date_creation').first()
        derniere_contribution = ContributionEvenement.objects.select_related('evenement').order_by('-date_creation').first()

        # === Listes pour les tableaux ===
        activites = Activite.objects.filter(actif=True).order_by('nom')
        evenements = Evenement.objects.all().order_by('-date_evenement')

        return {
            'solde_caisse_generale': solde_caisse_generale,
            'entrees_aujourdhui': entrees_aujourdhui,
            'sorties_aujourdhui': sorties_aujourdhui,
            'entrees_mois': entrees_mois,
            'sorties_mois': sorties_mois,
            'nombre_activites': nombre_activites,
            'nombre_evenements': nombre_evenements,
            'total_sessions': total_sessions,
            'total_transactions': total_transactions,
            'total_contributions': total_contributions,
            'derniere_transaction': derniere_transaction,
            'derniere_contribution': derniere_contribution,
            'activites': activites,
            'evenements': evenements,
        }