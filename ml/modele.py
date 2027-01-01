"""Modèle de catégorisation : TF-IDF du libellé + type/source/montant, classifieur linéaire."""
import re
import unicodedata

import numpy as np
import pandas as pd
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.preprocessing import OneHotEncoder


def norm(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', re.sub(r'\d+', '0', s)).strip()


class Modele:
    def _num(self, d):
        m = np.log10(d.montant_fcfa.to_numpy()); c = pd.cut(m, [-1, 2.5, 3, 3.3, 3.6, 4, 4.3, 4.6, 5, 5.3, 9], labels=False)
        return pd.DataFrame({'type': d.type_operation.to_numpy(), 'source': d.source.to_numpy(), 'tranche': c,
                             'txt': (d.type_operation + '_').to_numpy() + c.astype(str)})
    def _x(self, d, fit=False):
        l = d.libelle.map(norm); f = 'fit_transform' if fit else 'transform'
        return hstack([getattr(self.c, f)(l), getattr(self.w, f)(l), getattr(self.o, f)(self._num(d))]).tocsr()
    def fit(self, d):
        self.c = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=5, sublinear_tf=True, dtype=np.float32)
        self.w = TfidfVectorizer(ngram_range=(1, 2), min_df=3, dtype=np.float32)
        self.o = OneHotEncoder(handle_unknown='ignore', dtype=np.float32)
        self.m = SGDClassifier(loss='modified_huber', alpha=3e-6, max_iter=12, tol=None, random_state=0, n_jobs=4)
        self.m.fit(self._x(d, True), d.categorie); return self
    def predict(self, d): return self.m.predict(self._x(d))

    def predict_avec_confiance(self, d):
        """Renvoie (catégories, confiances). La confiance va de 0 à 1."""
        probabilites = self.m.predict_proba(self._x(d))
        meilleures = probabilites.argmax(axis=1)
        return self.m.classes_[meilleures], probabilites.max(axis=1)
