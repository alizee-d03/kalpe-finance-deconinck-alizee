"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from transactions.views import (
    accueil,
    detail,
    importer,
    inscription,
    plafonds,
    prevision,
    tableau_de_bord,
)

urlpatterns = [
    path("", accueil, name="accueil"),
    path("transactions/<str:transaction_id>/", detail, name="detail"),
    path("tableau-de-bord/", tableau_de_bord, name="tableau_de_bord"),
    path("plafonds/", plafonds, name="plafonds"),
    path("prevision/", prevision, name="prevision"),
    path("importer/", importer, name="importer"),
    path("inscription/", inscription, name="inscription"),
    path(
        "connexion/",
        LoginView.as_view(
            template_name="transactions/compte.html",
            extra_context={"titre": "Se connecter"},
            redirect_authenticated_user=True,
        ),
        name="connexion",
    ),
    path("deconnexion/", LogoutView.as_view(), name="deconnexion"),
    path("admin/", admin.site.urls),
]
