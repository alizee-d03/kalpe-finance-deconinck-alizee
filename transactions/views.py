from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.shortcuts import redirect, render

from .models import Transaction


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
        filtrees = filtrees.filter(
            Q(transaction_id__icontains=recherche)
            | Q(user_id__icontains=recherche)
            | Q(libelle__icontains=recherche)
            | Q(categorie__icontains=recherche)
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