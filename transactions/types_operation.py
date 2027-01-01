"""Déduit le type d'opération quand le relevé ne le donne pas (Wave et banque)."""
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

# 1 = mots identiques. 0,8 accepte « retarit » pour « retrait » (0,86)
# mais sépare « paiement » et « virement » (0,75).
RESSEMBLANCE_MINIMALE = 0.8

RETRAIT = ("retrait",)
VIREMENT = ("vir", "vire", "virement")
TRANSFERT = ("transfert", "tran", "envoi")
FRAIS = ("frais", "agios", "commission", "comm", "cotisation", "coti")
VIREMENT_EMIS = (
    *VIREMENT, "versement", "vers", "prelevement", "prel", "mutuelle", "mutu", "plan", "agence",
)
ENERGIE_EAU = ("woyofal", "senelec", "seneau", "eau")
TELEPHONE = ("pass", "forfait", "recharge", "rech", "credit", "fibre", "facture")

# « Baptême Aminata F. » : un prénom puis une initiale, donc une personne.
PERSONNE = re.compile(r"\b[a-z]\.$")


def deduire_type(source, sens, libelle):
    texte = _simplifier(libelle)
    mots = re.findall(r"[a-z]+", texte)
    premier = mots[:1]

    if sens == "credit":
        if source == "Banque" or _contient(premier, VIREMENT):
            return "virement_recu"
        return "transfert_recu"

    if _contient(premier, RETRAIT):
        return "retrait"

    if source == "Banque":
        if _contient(premier, FRAIS):
            return "frais"
        if _contient(premier, VIREMENT_EMIS):
            return "virement_emis"
        return "paiement_marchand"

    if _contient(premier, TRANSFERT) or PERSONNE.search(texte):
        return "transfert_envoye"
    if _contient(mots, ENERGIE_EAU):
        return "paiement_facture"
    if _contient(mots, TELEPHONE):
        return "achat_credit"
    return "paiement_marchand"


def _simplifier(libelle):
    """Minuscules, sans accents."""
    decompose = unicodedata.normalize("NFKD", libelle.lower())
    return decompose.encode("ascii", "ignore").decode().strip()


def _contient(mots, attendus):
    return any(_ressemble(mot, attendu) for mot in mots for attendu in attendus)


@lru_cache(maxsize=50_000)
def _ressemble(mot, attendu):
    if mot == attendu:
        return True
    # Sur un mot très court, une lettre de différence change tout : « vir » et « riz ».
    if len(attendu) < 5:
        return False
    if attendu in mot:  # mots collés : « retraitagent »
        return True
    return SequenceMatcher(None, mot, attendu).ratio() >= RESSEMBLANCE_MINIMALE
