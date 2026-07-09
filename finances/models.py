from django.db import models
from django.contrib.auth import get_user_model
from decimal import Decimal
from simple_history.models import HistoricalRecords

User = get_user_model()


# ============================================
# MODÈLE : MONITEUR
# ============================================
class Moniteur(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='moniteurs_crees'
    )
    history = HistoricalRecords()

    class Meta:
        ordering = ['nom', 'prenom']
        verbose_name = "Moniteur"
        verbose_name_plural = "Moniteurs"

    def __str__(self):
        return f"{self.prenom} {self.nom}"


# ============================================
# MODÈLE : SESSION DIMANCHE
# ============================================
class SessionDimanche(models.Model):
    date = models.DateField(unique=True, verbose_name="Date du dimanche")

    offre_premiere_classe = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Offrande Première Classe"
    )
    offre_deuxieme_classe = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Offrande Deuxième Classe"
    )
    offre_troisieme_classe = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Offrande Troisième Classe"
    )

    montant_transfere_caisse_generale = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        verbose_name="Montant transféré vers la Caisse Générale"
    )

    note = models.TextField(blank=True, verbose_name="Note / Remarque")

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='sessions_dimanche_crees'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date']
        verbose_name = "Session Dimanche"
        verbose_name_plural = "Sessions Dimanche"

    def __str__(self):
        return f"Dimanche du {self.date.strftime('%d/%m/%Y')}"

    # Propriétés calculées
    @property
    def total_classes(self):
        return (
            self.offre_premiere_classe +
            self.offre_deuxieme_classe +
            self.offre_troisieme_classe
        )

    @property
    def reste_apres_transfert(self):
        return self.total_classes - self.montant_transfere_caisse_generale


# ============================================
# MODÈLE : OFFRANDE MONITEUR
# ============================================
class OffrandeMoniteur(models.Model):
    session = models.ForeignKey(
        SessionDimanche,
        on_delete=models.CASCADE,
        related_name='offrandes_moniteurs',
        verbose_name="Session Dimanche"
    )
    moniteur = models.ForeignKey(
        Moniteur,
        on_delete=models.PROTECT,
        verbose_name="Moniteur"
    )
    montant = models.DecimalField(max_digits=10, decimal_places=2)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='offrandes_moniteurs_crees'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        unique_together = ('session', 'moniteur')
        verbose_name = "Offrande Moniteur"
        verbose_name_plural = "Offrandes des Moniteurs"

    def __str__(self):
        return f"{self.moniteur} - {self.montant} FC"


# ============================================
# MODÈLE : MOUVEMENT CAISSE GÉNÉRALE
# ============================================
class MouvementCaisseGenerale(models.Model):
    TYPES = [
        ('entree', 'Entrée'),
        ('sortie', 'Sortie'),
    ]

    date = models.DateField(verbose_name="Date du mouvement")
    type_mouvement = models.CharField(
        max_length=10, choices=TYPES, verbose_name="Type de mouvement"
    )
    montant = models.DecimalField(max_digits=12, decimal_places=2)
    motif = models.CharField(max_length=255, verbose_name="Motif")
    source_detail = models.CharField(
        max_length=200, blank=True,
        verbose_name="Détail de la source (ex: Transfert classes, Offrande Moniteur...)"
    )
    auteur = models.CharField(max_length=100, blank=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='mouvements_caisse_generale_crees'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date', '-date_creation']
        verbose_name = "Mouvement Caisse Générale"
        verbose_name_plural = "Mouvements Caisse Générale"

    def __str__(self):
        signe = "+" if self.type_mouvement == 'entree' else "-"
        return f"{signe}{self.montant} FC - {self.motif}"


# ============================================
# MODÈLE : ACTIVITÉ
# ============================================
class Activite(models.Model):
    nom = models.CharField(max_length=150, unique=True, verbose_name="Nom de l'activité")
    description = models.TextField(blank=True)
    actif = models.BooleanField(default=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='activites_crees'
    )
    history = HistoricalRecords()

    class Meta:
        ordering = ['nom']
        verbose_name = "Activité"
        verbose_name_plural = "Activités"

    def __str__(self):
        return self.nom

    def solde(self):
        entrees = self.transactions.filter(type='entree').aggregate(
            models.Sum('montant')
        )['montant__sum'] or Decimal('0')
        sorties = self.transactions.filter(type='sortie').aggregate(
            models.Sum('montant')
        )['montant__sum'] or Decimal('0')
        return entrees - sorties


# ============================================
# MODÈLE : TRANSACTION ACTIVITÉ
# ============================================
class TransactionActivite(models.Model):
    TYPES = [
        ('entree', 'Entrée'),
        ('sortie', 'Sortie'),
    ]

    activite = models.ForeignKey(
        Activite,
        on_delete=models.CASCADE,
        related_name='transactions',
        verbose_name="Activité"
    )
    date = models.DateField(verbose_name="Date de la transaction")
    type = models.CharField(max_length=10, choices=TYPES, verbose_name="Type")
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    motif = models.CharField(max_length=255)
    auteur = models.CharField(max_length=100, blank=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='transactions_activite_crees'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date', '-date_creation']
        verbose_name = "Transaction Activité"
        verbose_name_plural = "Transactions Activités"

    def __str__(self):
        signe = "+" if self.type == 'entree' else "-"
        return f"{signe}{self.montant} FC - {self.activite.nom}"


# ============================================
# MODÈLE : ÉVÉNEMENT
# ============================================
class Evenement(models.Model):
    nom = models.CharField(max_length=150, verbose_name="Nom de l'événement")
    date_evenement = models.DateField(verbose_name="Date de l'événement")
    description = models.TextField(blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='evenements_crees'
    )
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date_evenement']
        verbose_name = "Événement"
        verbose_name_plural = "Événements"

    def __str__(self):
        return f"{self.nom} ({self.date_evenement.strftime('%d/%m/%Y')})"

    def total_contributions(self):
        return self.contributions.aggregate(
            models.Sum('montant')
        )['montant__sum'] or Decimal('0')


# ============================================
# MODÈLE : CONTRIBUTION ÉVÉNEMENT
# ============================================
class ContributionEvenement(models.Model):
    evenement = models.ForeignKey(
        Evenement,
        on_delete=models.CASCADE,
        related_name='contributions',
        verbose_name="Événement"
    )
    nom_contributeur = models.CharField(max_length=150, verbose_name="Nom du contributeur")
    montant = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField(verbose_name="Date de la contribution")
    auteur = models.CharField(max_length=100, blank=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='contributions_evenement_crees'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        ordering = ['-date']
        verbose_name = "Contribution Événement"
        verbose_name_plural = "Contributions aux Événements"

    def __str__(self):
        return f"{self.nom_contributeur} - {self.montant} FC"