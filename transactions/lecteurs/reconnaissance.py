"""Reconnaît la source d'un relevé à son début, puis appelle le bon lecteur."""
import codecs
from io import StringIO

from . import banque, orange_money, wave
from .commun import ErreurLecture

FORMATS = (
    (b"Transaction ID,", "Wave", wave.ENCODAGE, wave.lire_wave),
    ("Référence;".encode("cp1252"), "Orange Money", orange_money.ENCODAGE, orange_money.lire_orange_money),
    (b"RELEVE DE COMPTE;", "Banque", banque.ENCODAGE, banque.lire_banque),
)


def lire_releve(octets):
    """Renvoie (source, lignes, rejets) à partir du contenu brut d'un fichier."""
    contenu = octets.removeprefix(codecs.BOM_UTF8)
    for debut, source, encodage, lire in FORMATS:
        if contenu.startswith(debut):
            try:
                texte = octets.decode(encodage)
            except UnicodeDecodeError as erreur:
                raise ErreurLecture(f"Encodage inattendu pour un relevé {source}.") from erreur
            return source, *lire(StringIO(texte, newline=""))
    raise ErreurLecture("Format non reconnu : ce n'est ni Wave, ni Orange Money, ni la banque.")
