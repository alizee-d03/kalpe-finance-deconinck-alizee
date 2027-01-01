from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db import transaction as db_transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from .alertes import calculer_alertes, nom_mois
from .corrections import corriger
from .forms import CorrectionForm, ImportForm, PlafondsForm
from .importation import importer_releve
from .lecteurs.commun import ErreurLecture
from .models import Categorie, Transaction
from .previsions import depenses_mensuelles, prevoir_mois_suivant
from .tableau_de_bord import choisir_periode, en_barres, resumer


def inscription(request):
    if request.user.is_authenticated:
        return redirect("accueil")

    formulaire = UserCreationForm(request.POST or None)
    if request.method == "POST" and formulaire.is_valid():
        login(request, formulaire.save())
        return redirect("accueil")

    return render(
        request,
        "transactions/compte.html",
        {"form": formulaire, "titre": "Créer un compte"},
    )


@login_required
def accueil(request):
    toutes = Transaction.objects.filter(proprietaire=request.user)

    recherche = request.GET.get("q", "").strip()
    source_choisie = request.GET.get("source", "").strip()
    sens_choisi = request.GET.get("sens", "").strip().lower()

    filtrees = toutes

    if recherche:
        # La page affiche « Logement », la base contient « LOGEM ».
        codes = [
            code for code, nom in Categorie.choices if recherche.lower() in nom.lower()
        ]
        filtrees = filtrees.filter(
            Q(transaction_id__icontains=recherche)
            | Q(user_id__icontains=recherche)
            | Q(libelle__icontains=recherche)
            | Q(categorie__icontains=recherche)
            | Q(categorie__in=codes)
        )

    if source_choisie:
        filtrees = filtrees.filter(source=source_choisie)

    if sens_choisi in {"debit", "credit"}:
        filtrees = filtrees.filter(sens=sens_choisi)
    else:
        sens_choisi = ""

    pagination = Paginator(filtrees, 25)
    page = pagination.get_page(request.GET.get("page"))

    total_debits = (
        toutes.filter(sens="debit").aggregate(total=Sum("montant_fcfa"))["total"]
        or 0
    )
    total_credits = (
        toutes.filter(sens="credit").aggregate(total=Sum("montant_fcfa"))["total"]
        or 0
    )
    sources = (
        toutes.order_by()
        .values_list("source", flat=True)
        .distinct()
        .order_by("source")
    )

    context = {
        "nombre_transactions": toutes.count(),
        "total_debits": total_debits,
        "total_credits": total_credits,
        "page": page,
        "sources": sources,
        "recherche": recherche,
        "source_choisie": source_choisie,
        "sens_choisi": sens_choisi,
    }
    return render(request, "transactions/accueil.html", context)


@login_required
def detail(request, transaction_id):
    transaction = get_object_or_404(
        Transaction, pk=transaction_id, proprietaire=request.user
    )
    formulaire = CorrectionForm(
        request.POST or None, initial={"categorie": transaction.categorie}
    )
    if request.method == "POST" and formulaire.is_valid():
        corriger(transaction, formulaire.cleaned_data["categorie"])
        return redirect("detail", transaction_id=transaction.pk)

    return render(
        request,
        "transactions/detail.html",
        {"transaction": transaction, "form": formulaire},
    )


@login_required
def importer(request):
    formulaire = ImportForm(request.POST or None, request.FILES or None)
    bilan = None
    if request.method == "POST" and formulaire.is_valid():
        try:
            bilan = importer_releve(
                request.user, formulaire.cleaned_data["fichier"].read()
            )
        except ErreurLecture as erreur:
            formulaire.add_error("fichier", str(erreur))

    return render(
        request, "transactions/importer.html", {"form": formulaire, "bilan": bilan}
    )


@login_required
def prevision(request):
    tableau = depenses_mensuelles(request.user)
    if tableau is None:
        return render(request, "transactions/prevision.html")

    a_venir = prevoir_mois_suivant(tableau)
    return render(
        request,
        "transactions/prevision.html",
        {"prevision": a_venir, "barres": en_barres(a_venir.lignes)},
    )


@login_required
def tableau_de_bord(request):
    tableau = depenses_mensuelles(request.user)
    if tableau is None:
        return render(request, "transactions/tableau_de_bord.html")

    mois_connus = list(tableau.columns)
    debut, fin = choisir_periode(
        mois_connus, request.GET.get("debut"), request.GET.get("fin")
    )
    context = {
        "choix_mois": [(mois, nom_mois(mois)) for mois in mois_connus],
        "debut": debut,
        "fin": fin,
        "resume": resumer(tableau, debut, fin),
        "alertes": calculer_alertes(request.user, tableau, prevoir_mois_suivant(tableau)),
        "a_des_plafonds": request.user.plafonds.exists(),
    }
    return render(request, "transactions/tableau_de_bord.html", context)


@login_required
def plafonds(request):
    actuels = dict(request.user.plafonds.values_list("categorie", "montant_fcfa"))
    formulaire = PlafondsForm(request.POST or None, initial=actuels)
    if request.method == "POST" and formulaire.is_valid():
        with db_transaction.atomic():
            for categorie, montant in formulaire.cleaned_data.items():
                if montant is None:
                    request.user.plafonds.filter(categorie=categorie).delete()
                else:
                    request.user.plafonds.update_or_create(
                        categorie=categorie, defaults={"montant_fcfa": montant}
                    )
        return redirect("tableau_de_bord")

    return render(request, "transactions/plafonds.html", {"form": formulaire})
