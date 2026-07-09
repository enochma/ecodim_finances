from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

app_name = 'finances'

urlpatterns = [
    path('dimanche/nouveau/', views.session_dimanche_create, name='session_dimanche_create'),
    path('dashboard/', views.dashboard, name='dashboard'),
    # Activités
    path('activites/', views.activite_list, name='activite_list'),
    path('activites/nouvelle/', views.activite_create, name='activite_create'),
    path('activites/<int:pk>/transaction/', views.transaction_activite_create, name='transaction_activite_create'),
    path('evenements/', views.evenement_list, name='evenement_list'),
    path('evenements/nouveau/', views.evenement_create, name='evenement_create'),
    path('evenements/<int:pk>/contribution/', views.contribution_evenement_create, name='contribution_evenement_create'),
    path('login/', auth_views.LoginView.as_view(template_name='finances/login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('evenements/contributions/', views.contribution_list, name='contribution_list'),
    path('evenements/<int:pk>/', views.evenement_detail, name='evenement_detail'),
    path("evenement/<int:pk>/pdf/", views.contribution_evenement_pdf, name="contribution_evenement_pdf"),
    path('caisse/sortie/', views.mouvement_caisse_create, name='mouvement_caisse_create'),
    path('caisse/rapport-pdf/', views.caisse_generale_pdf, name='caisse_generale_pdf'),
    path('activites/rapport-pdf/', views.activites_pdf, name='activites_pdf'),
]