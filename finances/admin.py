from django.contrib import admin
from django.contrib.auth import get_user_model
from simple_history.admin import SimpleHistoryAdmin

from .models import (
    Moniteur,
    SessionDimanche,
    OffrandeMoniteur,
    MouvementCaisseGenerale,
    Activite,
    TransactionActivite,
    Evenement,
    ContributionEvenement,
)

User = get_user_model()

def can_delete_financial_records(user):
    """Vérifie si l'utilisateur peut supprimer des mouvements financiers"""
    if user.is_superuser:
        return True
    return user.groups.filter(name='responsable').exists()
# ============================================
# FONCTION UTILITAIRE : Remplir automatiquement created_by
# ============================================
def save_model_with_user(self, request, obj, form, change):
    """Assigne automatiquement l'utilisateur connecté comme created_by"""
    if not obj.pk:  # Si c'est une création
        obj.created_by = request.user
    super(self.__class__, self).save_model(request, obj, form, change)


# ============================================
# ADMIN : MONITEUR
# ============================================
@admin.register(Moniteur)
class MoniteurAdmin(SimpleHistoryAdmin):
    list_display = ('prenom', 'nom', 'telephone', 'actif', 'date_creation')
    list_filter = ('actif',)
    search_fields = ('nom', 'prenom', 'telephone')
    ordering = ('nom', 'prenom')

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : SESSION DIMANCHE
# ============================================
@admin.register(SessionDimanche)
class SessionDimancheAdmin(SimpleHistoryAdmin):
    list_display = (
        'date',
        'total_classes',
        'montant_transfere_caisse_generale',
        'reste_apres_transfert',
        'created_by'
    )
    list_filter = ('date',)
    search_fields = ('note',)
    date_hierarchy = 'date'
    ordering = ('-date',)

    # === CORRECTION ICI ===
    readonly_fields = (
        'total_classes',
        'reste_apres_transfert',
        'created_by',
        'date_creation'
    )

    fieldsets = (
        (None, {
            'fields': (
                'date',
                ('offre_premiere_classe', 'offre_deuxieme_classe', 'offre_troisieme_classe'),
                'montant_transfere_caisse_generale',
                'note',
            )
        }),
        ('Informations de traçabilité (lecture seule)', {
            'fields': ('created_by', 'date_creation'),
            'classes': ('collapse',)
        }),
    )

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

# ============================================
# ADMIN : OFFRANDE MONITEUR
# ============================================
@admin.register(OffrandeMoniteur)
class OffrandeMoniteurAdmin(SimpleHistoryAdmin):
    list_display = ('session', 'moniteur', 'montant', 'created_by')
    list_filter = ('session__date', 'moniteur')
    search_fields = ('moniteur__nom', 'moniteur__prenom')

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : MOUVEMENT CAISSE GÉNÉRALE
# ============================================
@admin.register(MouvementCaisseGenerale)
class MouvementCaisseGeneraleAdmin(SimpleHistoryAdmin):
    list_display = ('date', 'type_mouvement', 'montant', 'motif', 'source_detail')
    list_filter = ('type_mouvement', 'date')
    search_fields = ('motif', 'source_detail')
    date_hierarchy = 'date'

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : ACTIVITÉ
# ============================================
@admin.register(Activite)
class ActiviteAdmin(SimpleHistoryAdmin):
    list_display = ('nom', 'actif', 'solde', 'date_creation')
    list_filter = ('actif',)
    search_fields = ('nom',)

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : TRANSACTION ACTIVITÉ
# ============================================
@admin.register(TransactionActivite)
class TransactionActiviteAdmin(SimpleHistoryAdmin):
    list_display = ('date', 'activite', 'type', 'montant', 'motif')
    list_filter = ('type', 'activite', 'date')
    search_fields = ('motif',)

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : ÉVÉNEMENT
# ============================================
@admin.register(Evenement)
class EvenementAdmin(SimpleHistoryAdmin):
    list_display = ('nom', 'date_evenement', 'total_contributions')
    list_filter = ('date_evenement',)
    search_fields = ('nom',)

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)


# ============================================
# ADMIN : CONTRIBUTION ÉVÉNEMENT
# ============================================
@admin.register(ContributionEvenement)
class ContributionEvenementAdmin(SimpleHistoryAdmin):
    list_display = ('date', 'evenement', 'nom_contributeur', 'montant')
    list_filter = ('evenement', 'date')
    search_fields = ('nom_contributeur',)

    def has_delete_permission(self, request, obj=None):
        return can_delete_financial_records(request.user)

    def save_model(self, request, obj, form, change):
        save_model_with_user(self, request, obj, form, change)
