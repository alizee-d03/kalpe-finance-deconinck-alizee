"""Reconnaît un même commerce malgré la casse, les accents, les abréviations et les fautes."""
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache

RESSEMBLANCE_MINIMALE = 0.85  # 1 = noms identiques

PREFIXE = re.compile(r"^(?:cb|achat|paie\.?|paiement)\s+(?:(?:marchand|marc\.?)\s+)?")
QUARTIERS = (
    "almadies", "colobane", "grand-yoff", "guediawaye", "keur-massar", "liberte", "medina",
    "mermoz", "ngor", "ouakam", "parcelles", "pikine", "plateau", "rufisque", "yoff",
)


def categorie_apprise(libelle, corrections):
    """Cherche le commerce le plus ressemblant parmi des corrections (libellé, catégorie).

    Les corrections vont de la plus ancienne à la plus récente ; à ressemblance égale, la plus
    récente gagne. Renvoie (catégorie, ressemblance), ou (None, 0) si rien n'est reconnu.
    """
    categorie_trouvee, meilleure = None, 0.0
    for libelle_corrige, categorie in corrections:
        score = ressemblance(libelle, libelle_corrige)
        if score >= max(meilleure, RESSEMBLANCE_MINIMALE):
            categorie_trouvee, meilleure = categorie, score
    return categorie_trouvee, meilleure


@lru_cache(maxsize=100_000)
def ressemblance(libelle_a, libelle_b):
    """De 0 (rien à voir) à 1 (même commerce)."""
    nom_a, nom_b = nom_commerce(libelle_a), nom_commerce(libelle_b)
    # « Taxi Faye 5 » et « Taxi Faye 3 » sont deux commerces différents.
    if not nom_a or not nom_b or _numeros(nom_a) != _numeros(nom_b):
        return 0.0

    court_a, court_b = _sans_quartier(nom_a), _sans_quartier(nom_b)
    paires = [(nom_a, nom_b), (court_a, nom_b), (nom_a, court_b)]
    # « Garage Yoff » et « Garage Ngor » : sans numéro, le quartier peut faire partie du nom.
    if _numeros(nom_a):
        paires.append((court_a, court_b))
    return max(_comparer(a, b) for a, b in paires)


@lru_cache(maxsize=20_000)
def nom_commerce(libelle):
    """« PAIEMENT MARCHAND Café Médina 2 » devient « cafe medina 2 »."""
    texte = unicodedata.normalize("NFKD", libelle.lower())
    texte = texte.encode("ascii", "ignore").decode()
    return PREFIXE.sub("", " ".join(texte.split()))


def _numeros(nom):
    return re.findall(r"\d+", nom)


@lru_cache(maxsize=20_000)
def _sans_quartier(nom):
    debut, _, dernier = nom.rpartition(" ")
    if debut and any(_proches(dernier, quartier) >= 0.8 for quartier in QUARTIERS):
        return debut
    return nom


def _comparer(nom_a, nom_b):
    mots_a, mots_b = nom_a.split(), nom_b.split()
    if len(mots_a) == len(mots_b):
        # « serv. » et « services » : on compare seulement le début du mot.
        for i, (a, b) in enumerate(zip(mots_a, mots_b)):
            if a.endswith(".") != b.endswith("."):
                longueur = min(len(a.rstrip(".")), len(b.rstrip(".")))
                mots_a[i], mots_b[i] = a[:longueur], b[:longueur]
    return _proches("".join(mots_a), "".join(mots_b))


def _proches(a, b):
    comparaison = SequenceMatcher(None, a, b, autojunk=False)
    # Estimation rapide, toujours trop haute : inutile de calculer plus si elle est déjà basse.
    if comparaison.quick_ratio() < 0.8:
        return 0.0
    return comparaison.ratio()
