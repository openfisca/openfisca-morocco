"""Plus-values immobilières et revenus de source étrangère.

Sources : Code Général des Impôts, articles 25, 61-II, 63, 65 et 73-II-C-2° /
F-5° / F-6° (lois de finances n° 43-06 pour 2007, n° 38-07 pour 2008, n° 43-10
pour 2011, n° 22-12 pour 2012 et n° 50-22 pour 2023).

Le profit net imposable est le prix de cession diminué des frais de cession,
moins le prix d'acquisition augmenté des frais d'acquisition évalués
forfaitairement à 15 % et des dépenses d'investissement (article 65). Le
coefficient de réévaluation du prix d'acquisition, publié annuellement par
l'administration, n'est pas encodé : la réévaluation n'est donc pas appliquée.

L'exonération de l'habitation principale exige huit ans de détention de 2007 à
2022 puis cinq ans à compter de 2023 (article 63-II-B) ; les cessions dont le
total annuel ne dépasse pas 60 000 DH en 2007 puis 140 000 DH pour les
cessions réalisées à compter du 17 mai 2012 sont exonérées (article 63-II-A).
La période annuelle 2012 résout le seuil au 1er janvier 2012 et conserve donc
60 000 DH (limite de modélisation annuelle).

Les revenus étrangers autres que les capitaux mobiliers sont compris dans le
revenu global pour leur montant brut (article 25) à compter de 2008 (date
d'ancrage choisie : le schéma 2007 n'est pas vérifié). Les revenus et profits
de capitaux mobiliers étrangers sont imposés à compter de 2008 (date d'ancrage
choisie) aux taux spécifiques de 30 % puis 15 % à compter de 2011 pour les
revenus, et de 20 % pour les profits ; avant 2008, une entrée non nulle lève
une erreur. Les conventions fiscales et les crédits d'impôt étrangers ne sont
pas modélisés.
"""

from numpy import maximum as max_, where
from openfisca_core.periods import YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_PATRIMOINE,
    DEBUT_REVENUS_CAPITAUX_ETRANGERS,
)
from openfisca_morocco.entities import Person


class prix_cession_immobilier(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Prix de cession de l'immeuble"
    reference = "https://www.tax.gov.ma"  # CGI, article 65


class prix_acquisition_immobilier(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Prix d'acquisition de l'immeuble cédé"
    reference = "https://www.tax.gov.ma"  # CGI, article 65


class frais_cession_immobilier(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Frais de cession de l'immeuble"
    reference = "https://www.tax.gov.ma"  # CGI, article 65


class depenses_investissement_immobilier(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Dépenses d'investissement sur l'immeuble cédé"
    reference = "https://www.tax.gov.ma"  # CGI, article 65


class total_cessions_immobilieres_annee(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Montant total des cessions d'immeubles de l'année"
    reference = "https://www.tax.gov.ma"  # CGI, article 63


class habitation_principale_cedee(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "L'immeuble cédé est l'habitation principale du contribuable"
    reference = "https://www.tax.gov.ma"  # CGI, article 63


class annees_detention_habitation(Variable):
    value_type = int
    entity = Person
    definition_period = YEAR
    default_value = 0
    label = "Années de détention de l'immeuble comme habitation principale"
    reference = "https://www.tax.gov.ma"  # CGI, article 63


class plus_value_immobiliere_imposable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Profit net imposable de cession d'immeuble"
    reference = "https://www.tax.gov.ma"  # CGI, article 65

    def formula(person, period, parameters):
        if period.start.year < DEBUT_PATRIMOINE:
            provided = (
                (person("prix_cession_immobilier", period) != 0)
                | (person("prix_acquisition_immobilier", period) != 0)
                | (person("frais_cession_immobilier", period) != 0)
                | (person("depenses_investissement_immobilier", period) != 0)
                | (person("total_cessions_immobilieres_annee", period) != 0)
                | person("habitation_principale_cedee", period)
                | (person("annees_detention_habitation", period) != 0)
            )
            if provided.any():
                raise ValueError("Property gains are only modelled from 2007.")
            return person.filled_array(0.0)
        params = parameters(period).impot_revenu.revenus_categoriels.patrimoine
        prix = max_(person("prix_cession_immobilier", period), 0)
        frais = max_(person("frais_cession_immobilier", period), 0)
        acquisition = max_(person("prix_acquisition_immobilier", period), 0)
        depenses = max_(person("depenses_investissement_immobilier", period), 0)

        total = person("total_cessions_immobilieres_annee", period)
        total = where(total > 0, total, prix)
        exonere_total = total <= params.seuil_exoneration_cessions

        residence = person("habitation_principale_cedee", period) & (
            person("annees_detention_habitation", period)
            >= params.duree_habitation_principale
        )

        cout = acquisition * (1 + params.frais_acquisition_forfait) + depenses
        profit = max_(prix - frais - cout, 0)
        return where(exonere_total | residence, 0.0, profit)


class impot_plus_value_immobiliere(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt sur le profit de cession d'immeuble"
    reference = "https://www.tax.gov.ma"  # CGI, article 73

    def formula(person, period, parameters):
        if period.start.year < DEBUT_PATRIMOINE:
            # The base raises when a property-gain input is supplied; return 0
            # only when the base itself is zero.
            person("plus_value_immobiliere_imposable", period)
            return person.filled_array(0.0)
        taux = parameters(
            period
        ).impot_revenu.revenus_categoriels.patrimoine.taux_plus_value_immobiliere
        return person("plus_value_immobiliere_imposable", period) * taux


class revenus_etrangers_bruts(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenus de source étrangère compris dans le revenu global"
    reference = "https://www.tax.gov.ma"  # CGI, article 25


class revenus_capitaux_etrangers_bruts(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenus bruts de capitaux mobiliers de source étrangère"
    reference = "https://www.tax.gov.ma"  # CGI, article 73


class profits_capitaux_etrangers(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Profits bruts de capitaux mobiliers de source étrangère"
    reference = "https://www.tax.gov.ma"  # CGI, article 73


class impot_capitaux_etrangers(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt sur les revenus et profits de capitaux étrangers"
    reference = "https://www.tax.gov.ma"  # CGI, article 73

    def formula(person, period, parameters):
        revenus = person("revenus_capitaux_etrangers_bruts", period)
        profits = person("profits_capitaux_etrangers", period)
        if period.start.year < DEBUT_REVENUS_CAPITAUX_ETRANGERS:
            if ((revenus != 0) | (profits != 0)).any():
                raise ValueError(
                    "Foreign capital income is only modelled from 2008; no "
                    "earlier rates are encoded."
                )
            return person.filled_array(0.0)
        params = parameters(period).impot_revenu.revenus_categoriels.patrimoine
        return (
            max_(revenus, 0) * params.taux_revenus_capitaux_etrangers
            + max_(profits, 0) * params.taux_profits_capitaux_etrangers
        )
