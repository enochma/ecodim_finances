from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import SessionDimancheForm, OffrandeMoniteurFormSet, TransactionActiviteForm, ContributionEvenementForm
from django.db.models import Sum
from .models import MouvementCaisseGenerale, Activite, Evenement, ContributionEvenement, TransactionActivite
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from django.db import transaction
from .decorators import group_required
from .services.session_service import SessionService
from .services.evenement_service import EvenementService
from .services.activite_service import ActiviteService
from .services.dashboard_service import DashboardService
from django.contrib.auth import logout   # ← Ajoute cette ligne
from datetime import timedelta
from django.utils import timezone
from django.db.models import Q
from reportlab.lib.units import cm
from datetime import datetime
from dateutil.relativedelta import relativedelta
from reportlab.lib.pagesizes import A4

@group_required('saisisseur', 'tresorier', 'responsable')
def session_dimanche_create(request):
    if request.method == 'POST':
        form = SessionDimancheForm(request.POST)
        formset = OffrandeMoniteurFormSet(request.POST)

        success, result, errors = SessionService.create_session(form, formset, request.user)

        if success:
            session = result
            messages.success(
                request,
                f"Session du {session.date.strftime('%d/%m/%Y')} enregistrée avec succès !"
            )
            return redirect('finances:session_dimanche_create')
        else:
            if "error" in errors:
                messages.error(request, f"Une erreur est survenue : {errors['error']}")
            else:
                form = errors.get("form", form)
                formset = errors.get("formset", formset)
                messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")

    else:
        form = SessionDimancheForm()
        formset = OffrandeMoniteurFormSet()

    context = {
        'form': form,
        'formset': formset,
        'title': 'Saisie des Offrandes du Dimanche',
    }
    return render(request, 'finances/session_dimanche_form.html', context)


def _creer_mouvements_caisse_generale(session, user):
    """Crée les mouvements en Caisse Générale liés à une session"""
    from .models import MouvementCaisseGenerale

    # 1. Transfert des classes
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

    # 2. Offrandes des moniteurs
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



@login_required
def dashboard(request):
    data = DashboardService.get_dashboard_data()
    activites = Activite.objects.filter(actif=True).order_by('nom')
    evenements = Evenement.objects.all().order_by('-date_evenement')

    context = {
        'title': 'Tableau de Bord - Écodim',
        'activites': activites,
        'evenements': evenements,
        **data   # On injecte toutes les données du service
    }
    return render(request, 'finances/dashboard.html', context)


@login_required
def activite_list(request):
    q = request.GET.get('q', '').strip()

    activites_qs = Activite.objects.filter(actif=True).order_by('nom')

    if q:
        activites_qs = activites_qs.filter(
            Q(nom__icontains=q) |
            Q(description__icontains=q)
        )

    activites_qs = activites_qs.annotate(
        solde_total=Sum('transactions__montant')
    )

    budget_total = activites_qs.aggregate(total=Sum('solde_total'))['total'] or 0
    activites_count = activites_qs.count()
    total_transactions = TransactionActivite.objects.filter(activite__actif=True).count()

    paginator = Paginator(activites_qs, 8)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'finances/activite_list.html', {
        'activites': page_obj,
        'page_obj': page_obj,
        'title': 'Liste des Activités',
        'q': q,
        'activites_count': activites_count,
        'budget_total': budget_total,
        'total_transactions': total_transactions,
    })
@group_required('saisisseur', 'tresorier', 'responsable')
def activite_create(request):
    """Créer une nouvelle activité"""
    if request.method == 'POST':
        nom = request.POST.get('nom')
        description = request.POST.get('description', '')

        if nom:
            Activite.objects.create(
                nom=nom,
                description=description,
                created_by=request.user
            )
            messages.success(request, f"Activité « {nom} » créée avec succès.")
            return redirect('finances:activite_list')
        else:
            messages.error(request, "Le nom de l'activité est obligatoire.")

    return render(request, 'finances/activite_create.html', {
        'title': 'Nouvelle Activité'
    })
@group_required('saisisseur', 'tresorier', 'responsable')
def transaction_activite_create(request, pk):
    """Ajouter une transaction (entrée/sortie) à une activité"""
    activite = get_object_or_404(Activite, pk=pk)

    if request.method == 'POST':
        form = TransactionActiviteForm(request.POST)

        success, transaction_obj, errors = ActiviteService.add_transaction(form, activite, request.user)

        if success:
            messages.success(request, "Transaction enregistrée avec succès.")
            return redirect('finances:activite_list')
        else:
            if isinstance(errors, dict) and "error" in errors:
                messages.error(request, f"Une erreur est survenue : {errors['error']}")
            else:
                form = errors
                messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")

    else:
        form = TransactionActiviteForm(initial={'activite': activite})

    context = {
        'form': form,
        'activite': activite,
        'title': f'Ajouter une transaction - {activite.nom}'
    }
    return render(request, 'finances/transaction_activite_form.html', context)

@login_required
def evenement_list(request):
    """Liste des événements"""
    evenements = Evenement.objects.all().order_by('-date_evenement')
    return render(request, 'finances/evenement_list.html', {
        'evenements': evenements,
        'title': 'Liste des Événements'
    })


@group_required('saisisseur', 'tresorier', 'responsable')
def evenement_create(request):
    """Créer un nouvel événement"""
    if request.method == 'POST':
        nom = request.POST.get('nom')
        date_evenement = request.POST.get('date_evenement')
        description = request.POST.get('description', '')

        if nom and date_evenement:
            Evenement.objects.create(
                nom=nom,
                date_evenement=date_evenement,
                description=description,
                created_by=request.user
            )
            messages.success(request, f"Événement « {nom} » créé avec succès.")
            return redirect('finances:evenement_list')
        else:
            messages.error(request, "Le nom et la date de l'événement sont obligatoires.")

    return render(request, 'finances/evenement_create.html', {
        'title': 'Nouvel Événement'
    })


@group_required('saisisseur', 'tresorier', 'responsable')
def contribution_evenement_create(request, pk):
    evenement = get_object_or_404(Evenement, pk=pk)

    if request.method == 'POST':
        form = ContributionEvenementForm(request.POST)

        if form.is_valid():
            contribution = form.save(commit=False)
            contribution.evenement = evenement
            contribution.created_by = request.user
            contribution.auteur = request.user.get_full_name() or request.user.username
            contribution.save()

            messages.success(request, "Contribution enregistrée avec succès.")
            return redirect('finances:evenement_detail', pk=evenement.pk)
    else:
        form = ContributionEvenementForm()

    return render(request, 'finances/contribution_evenement_form.html', {
        'form': form,
        'evenement': evenement,
        'title': f'Ajouter une contribution - {evenement.nom}',
    })

@login_required
def contribution_list(request):
    """Liste paginée de toutes les contributions aux événements"""
    contributions = ContributionEvenement.objects.select_related('evenement').order_by('-date')

    # Pagination (10 contributions par page)
    paginator = Paginator(contributions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'finances/contribution_list.html', {
        'page_obj': page_obj,
        'title': 'Liste des Contributeurs (Événements)'
    })


'''@login_required
def evenement_detail(request, pk):
    """Détail d'un événement avec liste paginée des contributeurs"""
    evenement = get_object_or_404(Evenement, pk=pk)

    # Récupère les contributions de cet événement
    contributions = ContributionEvenement.objects.filter(evenement=evenement).order_by('-date')

    # Pagination (10 contributeurs par page)
    paginator = Paginator(contributions, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'finances/evenement_detail.html', {
        'evenement': evenement,
        'page_obj': page_obj,
        'title': f"Détail - {evenement.nom}"
    })'''


from django.contrib.auth.views import LoginView
from .forms import CustomLoginForm

class CustomLoginView(LoginView):
    form_class = CustomLoginForm
    template_name = 'finances/login.html'




def logout_view(request):
    """Déconnexion de l'utilisateur et redirection vers la page de login"""
    logout(request)
    return redirect('finances:login')



from io import BytesIO
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.contrib.auth.decorators import login_required
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)



@login_required
def contribution_evenement_pdf(request, pk):
    evenement = get_object_or_404(Evenement, pk=pk)
    contributions = ContributionEvenement.objects.filter(evenement=evenement).order_by('-date')

    response = HttpResponse(content_type='application/pdf')
    filename = f"contributions_{evenement.nom}.pdf".replace(" ", "_")
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleCustom',
        parent=styles['Title'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#2563eb'),
        spaceAfter=8
    )
    subtitle_style = ParagraphStyle(
        'SubtitleCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        spaceAfter=10
    )
    normal_style = ParagraphStyle(
        'NormalCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=12,
        textColor=colors.HexColor('#0f172a')
    )
    small_style = ParagraphStyle(
        'SmallCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#64748b')
    )

    story = []

    story.append(Paragraph(f"Événement : {evenement.nom}", title_style))
    story.append(Paragraph(
        f"Date : {evenement.date_evenement.strftime('%d/%m/%Y') if evenement.date_evenement else '-'}",
        subtitle_style
    ))
    if evenement.description:
        story.append(Paragraph(evenement.description, small_style))

    story.append(Spacer(1, 8))

    total_contributions = contributions.count()
    total_montant = sum(c.montant or 0 for c in contributions)

    summary_data = [
        ['Contributeurs', 'Total'],
        [str(total_contributions), f"{total_montant:,.0f} FC".replace(",", " ")]
    ]

    summary_table = Table(summary_data, colWidths=[85 * mm, 85 * mm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#eff6ff')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('BACKGROUND', (0, 1), (-1, 1), colors.white),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor('#0f172a')),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#dbe4ef')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dbe4ef')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 14))

    table_data = [['Date', 'Contributeur', 'Montant', 'Enregistré par']]

    for c in contributions:
        table_data.append([
            c.date.strftime('%d/%m/%Y') if c.date else '-',
            c.nom_contributeur or '-',
            f"{c.montant:,.0f} FC".replace(",", " "),
            getattr(c, 'auteur', '-') or '-'
        ])

    table = Table(table_data, colWidths=[30 * mm, 70 * mm, 35 * mm, 35 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (2, 1), (2, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#dbe4ef')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fbff')]),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
    ]))
    story.append(table)

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#64748b'))
        canvas.drawString(18 * mm, 10 * mm, f"Écodim · {evenement.nom}")
        canvas.drawRightString(192 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)

    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    return response


@login_required
def evenement_detail(request, pk):
    evenement = get_object_or_404(Evenement, pk=pk)

    contributions = ContributionEvenement.objects.filter(evenement=evenement).order_by('-date')

    q = request.GET.get('q', '').strip()
    filter_value = request.GET.get('filter', 'all')

    if q:
        contributions = contributions.filter(
            Q(nom_contributeur__icontains=q) |
            Q(montant__icontains=q) |
            Q(auteur__icontains=q)
        )

    today = timezone.localdate()

    if filter_value == 'today':
        contributions = contributions.filter(date=today)
    elif filter_value == 'week':
        start_week = today - timedelta(days=today.weekday())
        end_week = start_week + timedelta(days=6)
        contributions = contributions.filter(date__range=(start_week, end_week))
    elif filter_value == 'month':
        contributions = contributions.filter(date__year=today.year, date__month=today.month)

    paginator = Paginator(contributions, 7)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'finances/evenement_detail.html', {
        'evenement': evenement,
        'page_obj': page_obj,
        'title': f"Détail - {evenement.nom}",
        'q': q,
        'filter_value': filter_value,
    })

from .forms import MouvementCaisseGeneraleForm
from .models import MouvementCaisseGenerale

@group_required('tresorier', 'responsable')
def mouvement_caisse_create(request):
    """Créer une sortie manuelle depuis la Caisse Générale"""
    if request.method == 'POST':
        form = MouvementCaisseGeneraleForm(request.POST)
        if form.is_valid():
            mouvement = form.save(commit=False)
            mouvement.type_mouvement = 'sortie'           # On force le type
            mouvement.created_by = request.user
            mouvement.auteur = request.user.get_full_name() or request.user.username
            mouvement.save()

            messages.success(request, "Sortie enregistrée avec succès dans la Caisse Générale.")
            return redirect('finances:dashboard')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = MouvementCaisseGeneraleForm()

    context = {
        'form': form,
        'title': 'Nouvelle sortie - Caisse Générale'
    }
    return render(request, 'finances/mouvement_caisse_form.html', context)


@group_required('tresorier', 'responsable')
def caisse_generale_pdf(request):
    """Rapport PDF de la Caisse Générale (avec responsable)"""

    report_type = request.GET.get('type', 'global')
    month_param = request.GET.get('month')
    year_param = request.GET.get('year')

    mouvements = MouvementCaisseGenerale.objects.all().order_by('date')
    report_title = "Rapport Caisse Générale - Global"

    # Filtrage (mensuel / annuel / global)
    if report_type == 'monthly' and month_param:
        try:
            year, month = map(int, month_param.split('-'))
            start_date = datetime(year, month, 1).date()
            end_date = start_date + relativedelta(months=1) - relativedelta(days=1)
            mouvements = mouvements.filter(date__range=[start_date, end_date])
            report_title = f"Rapport Caisse Générale - {start_date.strftime('%B %Y')}"
        except:
            pass

    elif report_type == 'yearly' and year_param:
        try:
            year = int(year_param)
            start_date = datetime(year, 1, 1).date()
            end_date = datetime(year, 12, 31).date()
            mouvements = mouvements.filter(date__range=[start_date, end_date])
            report_title = f"Rapport Caisse Générale - Année {year}"
        except:
            pass

    entrees = sum(m.montant for m in mouvements if m.type_mouvement == 'entree')
    sorties = sum(m.montant for m in mouvements if m.type_mouvement == 'sortie')
    solde = entrees - sorties

    response = HttpResponse(content_type='application/pdf')
    filename = f"rapport_caisse_{report_type}_{datetime.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    doc = SimpleDocTemplate(response, pagesize=A4,
                            rightMargin=1.3*cm, leftMargin=1.3*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'],
                                 fontSize=20, textColor=colors.HexColor('#1e3a8a'),
                                 alignment=1, spaceAfter=8)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                    fontSize=11, textColor=colors.HexColor('#475569'),
                                    alignment=1, spaceAfter=20)

    elements.append(Paragraph(report_title, title_style))
    elements.append(Paragraph(f"Écodim John Springer - Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}", subtitle_style))

    # Résumé
    summary_data = [
        ['Solde Actuel', f'{solde:,.0f} FC'],
        ['Total Entrées', f'{entrees:,.0f} FC'],
        ['Total Sorties', f'{sorties:,.0f} FC'],
    ]

    summary_table = Table(summary_data, colWidths=[8*cm, 6*cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f1f5f9')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # Tableau des mouvements avec Responsable
    elements.append(Paragraph("<b>Détail des Mouvements</b>", styles['Heading2']))
    elements.append(Spacer(1, 8))

    table_data = [['Date', 'Type', 'Motif', 'Montant (FC)', 'Responsable']]

    for m in mouvements:
        table_data.append([
            m.date.strftime('%d/%m/%Y'),
            'Entrée' if m.type_mouvement == 'entree' else 'Sortie',
            m.motif[:45],
            f"{m.montant:,.0f}",
            m.auteur or "—"
        ])

    movement_table = Table(table_data, colWidths=[2.5*cm, 2*cm, 6.5*cm, 3*cm, 3.5*cm])
    movement_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(movement_table)

    doc.build(elements)
    return response


@group_required('tresorier', 'responsable')
def activites_pdf(request):
    """Rapport PDF détaillé des activités avec les responsables des transactions"""

    activites = Activite.objects.filter(actif=True).prefetch_related('transactions').order_by('nom')

    budget_total = sum(a.solde() for a in activites)
    total_transactions = sum(a.transactions.count() for a in activites)

    response = HttpResponse(content_type='application/pdf')
    filename = f"rapport_activites_{datetime.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    doc = SimpleDocTemplate(response, pagesize=A4,
                            rightMargin=1.2*cm, leftMargin=1.2*cm,
                            topMargin=1.5*cm, bottomMargin=1.5*cm)

    elements = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'],
                                 fontSize=20, textColor=colors.HexColor('#1e3a8a'),
                                 alignment=1, spaceAfter=8)
    subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'],
                                    fontSize=11, textColor=colors.HexColor('#475569'),
                                    alignment=1, spaceAfter=20)
    section_style = ParagraphStyle('Section', parent=styles['Heading2'],
                                   fontSize=12, textColor=colors.HexColor('#1e40af'),
                                   spaceBefore=12, spaceAfter=6)

    elements.append(Paragraph("RAPPORT DÉTAILLÉ DES ACTIVITÉS", title_style))
    elements.append(Paragraph(f"Écodim John Springer — Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M')}", subtitle_style))

    # === RÉSUMÉ GLOBAL ===
    summary_data = [
        ['Nombre d’activités', str(activites.count())],
        ['Budget total', f'{budget_total:,.0f} FC'],
        ['Total transactions', str(total_transactions)],
    ]

    summary_table = Table(summary_data, colWidths=[8*cm, 6*cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f1f5f9')),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 11),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
        ('TOPPADDING', (0, 0), (-1, -1), 9),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # === DÉTAIL PAR ACTIVITÉ ===
    for activite in activites:
        transactions = activite.transactions.all().order_by('-date')

        elements.append(Paragraph(f"<b>{activite.nom}</b> — Solde : <b>{activite.solde():,.0f} FC</b>", section_style))

        if transactions.exists():
            # En-tête du tableau des transactions
            trans_data = [['Date', 'Type', 'Motif', 'Montant', 'Responsable']]

            for t in transactions:
                trans_data.append([
                    t.date.strftime('%d/%m/%Y'),
                    'Entrée' if t.type == 'entree' else 'Sortie',
                    t.motif[:40],
                    f"{t.montant:,.0f}",
                    t.auteur or "—"
                ])

            trans_table = Table(trans_data, colWidths=[2.5*cm, 2*cm, 6.5*cm, 2.8*cm, 3.5*cm])
            trans_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#334155')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            elements.append(trans_table)
        else:
            elements.append(Paragraph("<i>Aucune transaction enregistrée pour cette activité.</i>", styles['Normal']))

        elements.append(Spacer(1, 12))

    doc.build(elements)
    return response