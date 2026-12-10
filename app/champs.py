"""FENETRE : champs numériques des barres d'outils.

Règle d'interface (voir CLAUDE.md, « Interface ») :
- saisie libre, avec virgule ou point ;
- flèches haut / bas du clavier et boutons pour monter ou descendre ;
- une valeur tapée s'applique avec Entrée ou en quittant le champ.
"""

from PySide6.QtCore import QLocale
from PySide6.QtWidgets import QDoubleSpinBox, QSpinBox

LOCALE = QLocale(QLocale.Language.French, QLocale.Country.France)


class ChampDecimal(QDoubleSpinBox):
    """Nombre à virgule. Le point est accepté et devient une virgule."""

    def __init__(self, mini, maxi, pas, decimales, suffixe="", infobulle=""):
        super().__init__()
        self.setLocale(LOCALE)
        self.setRange(mini, maxi)
        self.setSingleStep(pas)
        self.setDecimals(decimales)
        self.setSuffix(suffixe)
        self.setToolTip(infobulle)
        self.setKeyboardTracking(False)
        self.setAccelerated(True)

    def validate(self, texte, position):
        return super().validate(texte.replace(".", ","), position)

    def valueFromText(self, texte):
        return super().valueFromText(texte.replace(".", ","))


class ChampEntier(QSpinBox):
    """Nombre entier."""

    def __init__(self, mini, maxi, suffixe="", infobulle=""):
        super().__init__()
        self.setLocale(LOCALE)
        self.setRange(mini, maxi)
        self.setSuffix(suffixe)
        self.setToolTip(infobulle)
        self.setKeyboardTracking(False)
        self.setAccelerated(True)
