from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

class Command(BaseCommand):
    help = 'Crée les 4 groupes RBAC pour Écodim'

    def handle(self, *args, **options):
        # Liste des groupes à créer
        groups = ['responsable', 'tresorier', 'saisisseur', 'lecteur']

        for group_name in groups:
            group, created = Group.objects.get_or_create(name=group_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Groupe "{group_name}" créé'))
            else:
                self.stdout.write(f'Groupe "{group_name}" existe déjà')

        # Optionnel : Ajouter des permissions de base au groupe "responsable"
        try:
            responsable = Group.objects.get(name='responsable')
            # Tu peux ajouter des permissions ici plus tard si besoin
            self.stdout.write(self.style.SUCCESS('Groupes RBAC initialisés avec succès.'))
        except Group.DoesNotExist:
            pass