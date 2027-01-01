"""Enregistre un relevé sur le compte d'un utilisateur, sans doublon."""
from dataclasses import dataclass, field

from .categorisation import categoriser
from .corrections import appliquer_corrections
from .lecteurs.commun import Rejet
from .lecteurs.reconnaissance import lire_releve
from .models import Transaction
from .types_operation import deduire_type


@dataclass
class Bilan:
    source: str
    ajoutees: int = 0
    doublons: int = 0
    rejets: list = field(default_factory=list)


def importer_releve(utilisateur, octets):
    source, lignes, rejets = lire_releve(octets)
    bilan = Bilan(source, rejets=rejets)

    cles = [_cle(utilisateur, ligne) for ligne in lignes]
    connues = utilisateur.transactions.in_bulk(cles)
    nouvelles = []

    for cle, ligne in zip(cles, lignes):
        connue = connues.get(cle)
        if connue is None:
            connues[cle] = Transaction(
                transaction_id=cle,
                proprietaire=utilisateur,
                date_heure=ligne.date_heure,
                source=ligne.source,
                type_operation=ligne.type_operation
                or deduire_type(ligne.source, ligne.sens, ligne.libelle),
                libelle=ligne.libelle,
                montant_fcfa=ligne.montant_fcfa,
                sens=ligne.sens,
            )
            nouvelles.append(connues[cle])
        elif _meme_contenu(connue, ligne):
            bilan.doublons += 1
        else:
            bilan.rejets.append(
                Rejet(ligne.numero, "identifiant déjà importé avec un contenu différent")
            )

    categoriser(nouvelles)
    appliquer_corrections(utilisateur, nouvelles)  # passe avant le modèle
    Transaction.objects.bulk_create(nouvelles)
    bilan.ajoutees = len(nouvelles)
    bilan.rejets.sort(key=lambda rejet: rejet.numero)
    return bilan


def _cle(utilisateur, ligne):
    """Le numéro du compte fait partie de la clé : deux comptes ne se gênent jamais."""
    return f"{utilisateur.pk}-{ligne.transaction_id}"


def _meme_contenu(transaction, ligne):
    return all(
        getattr(transaction, champ) == getattr(ligne, champ)
        for champ in ("date_heure", "libelle", "montant_fcfa", "sens")
    )
