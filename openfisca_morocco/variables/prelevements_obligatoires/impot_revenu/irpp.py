"""Impôt sur le revenu (IR) — revenus salariaux et assimilés.

Pipeline encoded from the Code Général des Impôts (Loi n° 43-06):

- article 56: salarial income subject to the IR (salary, allowances, benefits in
  cash or in kind)
- article 57-1°: justified professional-expense allowances are exempt
- article 58: benefits in kind are assessed at their real value
- article 59: forfaitary professional-expense deduction on gross taxable pay,
  the base excluding benefits in cash or in kind
  (17 % capped at 24 000 DH in 2007–2008; 20 % capped at 28 000 DH in 2009;
  20 % capped at 30 000 DH from 2010 to 2022; 35 % up to 78 000 DH of gross
  annual pay, 25 % above, both capped at 35 000 DH from 2023 to 2026, the
  general schedule of article 59-I-A; flat 45 % capped at 35 000 DH from 2027,
  the 25 % general rate being replaced and the special forfait of article
  59-I-B abrogated); social contributions are deducted separately, not from the
  forfait base
- article 73-I: progressive annual scale on net taxable income (2007–2008,
  2009, 2010–2024 and 2025–2026 scales; 2027–2030 transitional scales of
  article 247-XXXXVII; 2031 target scale)
- article 74: 180 DH deduction per dependent in 2007–2008, 360 DH from 2009 to
  2024, 500 DH in 2025, 600 DH in 2026 and 700 DH from 2027, capped at 6
  dependents. The article 74-II conditions (spouse, children up to 21 or 25 in
  studies, disability waiver and the exempt-bracket income ceiling) are computed
  from 2007 from household roles and narrow declarations; the legacy
  `nombre_personnes_a_charge` input still overrides the formula. The 27-year
  age limit of the 2026 CGI finding aid is not encoded (point à vérifier), nor
  are the woman-taxpayer clause and the first-day-of-next-month transitions.

Salary and exempt remuneration inputs are monthly amounts. Annual totals can
still be supplied and are divided between months by OpenFisca. The taxable
income pipeline, contribution deduction and family-dependent count remain
annual: the CGI scale is applied once to the year's income, not month by month.

The monthly withholding pipeline (`salaire_net_imposable_mensuel` onwards)
applies the same articles for **monthly** periods from 2007 (a modelling
choice: the annual barème and deductions are prorated to the month). It is
a payroll estimate and does not replace the annual assessment: only constant
pay makes the twelve withholdings add up to the annual tax. The annual
reconciliation outputs sum those withholdings (`ir_prelevement_source_annuel`),
credit them and the non-liberatory rental withholding on the annual tax
(`credit_retenues_ir`) and report the excess as a refund
(`remboursement_retenues_ir`, CGI article 241 bis-I; enacting BO page point à
vérifier). The complementary cotisation minimale stays outside the credit and
is not refundable; liberatory withholdings, including the single-client service
surplus, are excluded. `impot_sur_le_revenu` keeps its historical meaning and
formula.
"""

from numpy import float64, maximum as max_, minimum as min_, sum as sum_, where
from openfisca_core.holders import set_input_divide_by_period
from openfisca_core.model_api import ADD
from openfisca_core.periods import MONTH, YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_BAREME_IR,
    DEBUT_CAPITAUX_MOBILIERS,
    DEBUT_FRAIS_PROFESSIONNELS,
    DEBUT_FRAIS_PROFESSIONNELS_TAUX_MULTIPLES,
    DEBUT_PLUS_VALUES_NON_COTEES,
    DEBUT_RETENUE_FONCIERE,
    DEBUT_RETENUE_MENSUELLE,
    DEBUT_REVENUS_ETRANGERS,
    DEBUT_REVENUS_FONCIERS,
)
from openfisca_morocco.entities import Household, Person


def _plafond_tranche_exoneree(bareme):
    """Upper bound of the zero-rate bracket of the annual barème.

    Art. 74-II caps the dependent child's annual global income at the
    exempt bracket of the art. 73-I scale. The bound is read from the scale
    in force for the period (first threshold whose rate is above zero).
    """
    for seuil, taux in zip(bareme.thresholds, bareme.rates):
        if taux > 0:
            return seuil
    return bareme.thresholds[-1]


class salaire_brut_global(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = "Rémunération brute globale mensuelle (traitements, indemnités, salaires, avantages en argent ou en nature)"
    reference = "https://www.tax.gov.ma"  # CGI, article 56

    def formula(person, period, parameters):
        # La prime d'ancienneté légale est un élément du salaire brut. Si
        # l'appelant fournit directement `salaire_brut_global`, son entrée
        # remplace cette formule : il doit alors y inclure la prime, les
        # heures supplémentaires, les avantages en nature et l'indemnité de
        # frais professionnels.
        return (
            person("salaire_de_base", period)
            + person("prime_anciennete_legale", period)
            + person("remuneration_heures_supplementaires", period)
            + person("avantages_en_nature", period)
            + person("indemnite_frais_professionnels", period)
        )


class avantages_en_nature(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Avantages en nature mensuels (logement, véhicule, nourriture...), "
        "évalués à leur valeur réelle"
    )
    reference = "https://www.tax.gov.ma"  # CGI, articles 56 et 58

    # Entrée : la valeur réelle est déclarée par l'employeur (art. 58-I) ; la
    # retenue éventuelle opérée sur le salaire s'en déduit. L'avantage entre
    # dans le revenu brut imposable mais pas dans l'assiette du forfait de
    # l'article 59.


class indemnite_frais_professionnels(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Indemnité mensuelle destinée à couvrir des frais professionnels "
        "justifiés, exonérée de l'IR"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 57-1°

    # Entrée : seule la fraction justifiée est exonérée. L'exception des
    # titulaires du forfait de l'article 59-I-B/C ne s'applique pas ici, ces
    # catégories professionnelles n'étant pas modélisées. L'indemnité fait
    # partie du brut : ne pas la compter aussi dans `elements_exoneres`.


class elements_exoneres(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = "Éléments mensuels de rémunération exonérés de l'IR"
    reference = "https://www.tax.gov.ma"  # CGI, article 57

    # Entrée : autres éléments exonérés que l'indemnité de frais
    # professionnels, qui a sa propre variable.


class cotisations_sociales_obligatoires(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Cotisations sociales obligatoires à la charge du salarié (CNSS, AMO, retraite)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 58

    def formula(person, period, parameters):
        return person("cotisations_sociales_salarie", period, options=[ADD])


class conjoint_a_charge(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "Conjoint à charge au sens de l'article 74-II du CGI"
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    # Entrée déclarative portée par le contribuable. L'appelant déclare son
    # conjoint à charge pour un seul contribuable du ménage : la clause de la
    # femme contribuable (art. 74-II) et la non-cumulation entre deux
    # contribuables ne sont pas contrôlées par le modèle.


class enfant_legalement_recueilli(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "Enfant légalement recueilli au sens de l'article 74-II du CGI"
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    # Entrée déclarative portée par l'enfant. Un enfant déjà rattaché au rôle
    # `children` du ménage n'a pas besoin de ce drapeau. Un membre du ménage
    # marqué vrai est compté comme enfant à charge (même s'il relève du rôle
    # `adults`) et ne réclame pas lui-même les autres enfants du ménage.


class enfant_poursuit_etudes(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "Enfant à charge poursuivant ses études (article 74-II du CGI)"
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    # Entrée déclarative portée par l'enfant : elle porte la limite d'âge de
    # 25 ans au lieu de 21 ans (art. 74-II).


class enfant_handicape_ir(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    default_value = False
    label = "Enfant à charge en situation de handicap (article 74-II du CGI)"
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    # Entrée déclarative portée par l'enfant : la dérogation de l'article 74-II
    # supprime la limite d'âge. Distincte de `enfant_handicape` (aide sociale
    # directe). Le handicap ne dispense pas de la condition de revenu.


class enfant_a_charge_ir(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    label = (
        "Enfant à charge de l'article 74-II (rôle `children` ou enfant "
        "légalement recueilli, limite d'âge de 21 ou 25 ans en cas d'études, "
        "dérogation handicap, revenu annuel dans la tranche exonérée)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    def formula(person, period, parameters):
        if period.start.year < DEBUT_BAREME_IR:
            return person.filled_array(False)
        params = parameters(period).impot_revenu.deductions.charges_famille
        bareme = parameters(period).impot_revenu.bareme
        plafond_revenu = _plafond_tranche_exoneree(bareme)
        du_foyer = person.has_role(Household.CHILD) | person(
            "enfant_legalement_recueilli", period
        )
        age = person("age", period.first_month)
        handicap = person("enfant_handicape_ir", period)
        etudes = person("enfant_poursuit_etudes", period)
        limite_age = where(etudes, params.age_max_enfant_etudes, params.age_max_enfant)
        age_ok = (age <= limite_age) | handicap
        revenus = person("revenu_global_imposable", period)
        return du_foyer & age_ok & (revenus <= plafond_revenu)


class nombre_enfants_a_charge_ir(Variable):
    value_type = int
    entity = Household
    definition_period = YEAR
    label = "Nombre d'enfants à charge de l'article 74-II dans le ménage"
    reference = "https://www.tax.gov.ma"  # CGI, article 74-II

    def formula(household, period, parameters):
        if period.start.year < DEBUT_BAREME_IR:
            return household.filled_array(0)
        return household.sum(household.members("enfant_a_charge_ir", period))


class nombre_personnes_a_charge(Variable):
    value_type = int
    entity = Person
    definition_period = YEAR
    label = (
        "Nombre de personnes à charge (conjoint déclaré et enfants "
        "éligibles de l'article 74-II ; un nombre fourni en entrée reste "
        "prioritaire)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 74

    # Si l'appelant fournit `nombre_personnes_a_charge` en entrée, OpenFisca
    # utilise sa valeur au lieu de cette formule (compatibilité ascendante).
    # Sinon le nombre est dérivé des déclarations étroites et des rôles du
    # ménage. Un enfant à charge du foyer ne réclame pas les enfants du ménage
    # comme ses propres personnes à charge. Le plafond de six personnes est
    # appliqué par `deduction_charges_famille`.
    def formula(person, period, parameters):
        if period.start.year < DEBUT_BAREME_IR:
            return person.filled_array(0)
        enfants = person.household("nombre_enfants_a_charge_ir", period)
        conjoint = person("conjoint_a_charge", period).astype(int)
        est_enfant_du_foyer = person.has_role(Household.CHILD) | person(
            "enfant_legalement_recueilli", period
        )
        return conjoint + where(est_enfant_du_foyer, 0, enfants)


class salaire_brut_imposable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Rémunération brute imposable (brut global moins éléments exonérés)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 56 à 58

    def formula(person, period, parameters):
        months = period.get_subperiods(MONTH)
        # Annual totals split into float32 months can accumulate rounding error.
        # Sum in float64 before OpenFisca casts the annual result to float32.
        return (
            sum_(
                [person("salaire_brut_global", month) for month in months],
                axis=0,
                dtype=float64,
            )
            - sum_(
                [person("elements_exoneres", month) for month in months],
                axis=0,
                dtype=float64,
            )
            - sum_(
                [person("indemnite_frais_professionnels", month) for month in months],
                axis=0,
                dtype=float64,
            )
        )


class frais_professionnels(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Déduction forfaitaire pour frais professionnels (article 59)"
    reference = "https://www.tax.gov.ma"  # CGI, article 59

    def formula(person, period, parameters):
        if period.start.year < DEBUT_FRAIS_PROFESSIONNELS:
            raise ValueError("The IR pipeline is only modelled from 2007.")
        params = parameters(period).impot_revenu.deductions.frais_professionnels
        # Art. 59-I: the forfait applies to the gross art. 56 income less the
        # art. 57 exempt elements, excluding benefits in cash or in kind.
        # Social contributions are deducted separately (art. 59-II), not from
        # the forfait base.
        mois = period.get_subperiods(MONTH)
        avantages = sum_(
            [person("avantages_en_nature", month) for month in mois],
            axis=0,
            dtype=float64,
        )
        base = person("salaire_brut_imposable", period) - avantages
        if period.start.year < DEBUT_FRAIS_PROFESSIONNELS_TAUX_MULTIPLES:
            taux = params.taux_2010_2022
        else:
            taux = where(
                base <= params.seuil_taux_basse_remuneration,
                params.taux_basse_remuneration,
                params.taux_haute_remuneration,
            )
        return min_(base * taux, params.plafond)


class salaire_net_imposable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Salaire net imposable annuel (assiette du barème)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 58 et 59

    def formula(person, period, parameters):
        assiette = (
            person("salaire_brut_imposable", period)
            - person("cotisations_sociales_obligatoires", period)
            - person("frais_professionnels", period)
        )
        return max_(assiette, 0)


class revenu_professionnel_net(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenu professionnel net annuel (régime du résultat net réel ou simplifié)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 30 à 39

    # Entrée : bénéfice net après charges déductibles. Un déficit est accepté ;
    # le report est porté par `deficit_professionnel_reportable`.


class revenus_fonciers_bruts(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenus fonciers bruts annuels (loyers encaissés)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 61 et 64-I


class revenu_foncier_net(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenu foncier net imposable (brut moins abattement de 40 %)"
    reference = "https://www.tax.gov.ma"  # CGI, article 64-II

    def formula(person, period, parameters):
        brut = person("revenus_fonciers_bruts", period)
        if period.start.year < DEBUT_REVENUS_FONCIERS:
            if (brut != 0).any():
                raise ValueError(
                    "Rental income is only modelled from 2007; no earlier "
                    "rules are encoded."
                )
            return person.filled_array(0.0)
        params = parameters(
            period
        ).impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers
        return max_(brut.astype(float64) * (1 - params.abattement), 0)


class retenue_fonciere(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Retenue à la source sur les revenus fonciers, imputable sur l'IR"
    reference = "https://www.tax.gov.ma"  # CGI, articles 73-II et 160 bis

    def formula(person, period, parameters):
        brut = person("revenus_fonciers_bruts", period)
        if period.start.year < DEBUT_RETENUE_FONCIERE:
            if (brut != 0).any():
                raise ValueError(
                    "Rental withholding is only modelled from 2025; no pre-2025 "
                    "threshold is encoded."
                )
            return person.filled_array(0.0)
        params = parameters(
            period
        ).impot_revenu.revenus_categoriels.taux_et_seuils.revenus_fonciers
        brut = brut.astype(float64)
        return where(
            brut <= params.seuil_exoneration_retenue,
            0.0,
            where(
                brut < params.seuil_taux_reduit,
                brut * params.taux_reduit,
                brut * params.taux_normal,
            ),
        )


class revenu_etranger_imposable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Revenu étranger imposable au barème"
    reference = "https://www.tax.gov.ma"  # CGI, article 25

    def formula(person, period, parameters):
        brut = person("revenus_etrangers_bruts", period)
        if period.start.year < DEBUT_REVENUS_ETRANGERS and (brut != 0).any():
            raise ValueError(
                "Foreign income is only modelled from 2008; no pre-2008 rules "
                "are encoded."
            )
        return max_(brut, 0)


class revenu_global_imposable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Revenu global imposable au barème (salaires, pensions, professionnel, "
        "foncier, étranger)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, articles 22 et 25

    def formula(person, period, parameters):
        # Chaque catégorie est déterminée distinctement (art. 25) : un déficit
        # professionnel ne s'impute pas sur les salaires ou le foncier.
        # `revenu_professionnel_imposable` applique déjà le report et le plancher.
        total = (
            person("salaire_net_imposable", period)
            + person("pension_nette_imposable_annuelle", period)
            + person("revenu_professionnel_imposable", period)
            + where(
                person("option_foncier_liberatoire", period),
                0.0,
                person("revenu_foncier_net", period),
            )
            + person("revenu_etranger_imposable", period)
        )
        return max_(total, 0)


class dividendes_bruts(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Produits bruts d'actions et parts sociales"
    reference = "https://www.tax.gov.ma"  # CGI, articles 13 et 66-I-A


class interets_bruts(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Produits bruts de placements à revenu fixe"
    reference = "https://www.tax.gov.ma"  # CGI, articles 14 et 66-I-B


class plus_values_actions_cotees(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Profits nets de cession d'actions cotées en bourse"
    reference = "https://www.tax.gov.ma"  # CGI, article 66-II


class plus_values_titres_non_cotes(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Profits nets de cession de titres non cotés et de créances"
    reference = "https://www.tax.gov.ma"  # CGI, article 66-II


class impot_dividendes(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt libératoire sur les dividendes"
    reference = "https://www.tax.gov.ma"  # CGI, article 73-II-B-7°

    def formula(person, period, parameters):
        if period.start.year < DEBUT_CAPITAUX_MOBILIERS:
            if (person("dividendes_bruts", period) != 0).any():
                raise ValueError(
                    "Capital income is only modelled from 2007; no earlier "
                    "rates are encoded."
                )
            return person.filled_array(0.0)
        taux = parameters(
            period
        ).impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_dividendes
        return max_(person("dividendes_bruts", period).astype(float64), 0) * taux


class impot_interets(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt libératoire sur les produits de placements à revenu fixe"
    reference = "https://www.tax.gov.ma"  # CGI, article 73-II-G-3°

    def formula(person, period, parameters):
        if period.start.year < DEBUT_CAPITAUX_MOBILIERS:
            if (person("interets_bruts", period) != 0).any():
                raise ValueError(
                    "Capital income is only modelled from 2007; no earlier "
                    "rates are encoded."
                )
            return person.filled_array(0.0)
        taux = parameters(
            period
        ).impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers.taux_interets
        return max_(person("interets_bruts", period).astype(float64), 0) * taux


class impot_plus_values(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt sur les profits de cession de valeurs mobilières"
    reference = "https://www.tax.gov.ma"  # CGI, article 73-II-C-1° et F-2°

    def formula(person, period, parameters):
        actions = person("plus_values_actions_cotees", period)
        titres = person("plus_values_titres_non_cotes", period)
        if period.start.year < DEBUT_CAPITAUX_MOBILIERS:
            if ((actions != 0) | (titres != 0)).any():
                raise ValueError(
                    "Capital income is only modelled from 2007; no earlier "
                    "rates are encoded."
                )
            return person.filled_array(0.0)
        params = parameters(
            period
        ).impot_revenu.revenus_categoriels.taux_et_seuils.capitaux_mobiliers
        impot_actions = max_(actions, 0) * params.taux_plus_values_cotees
        if period.start.year < DEBUT_PLUS_VALUES_NON_COTEES:
            if (titres != 0).any():
                raise ValueError(
                    "Non-listed securities gains are only modelled from 2010; "
                    "the pre-2010 rate is not verified."
                )
            return impot_actions
        return impot_actions + max_(titres, 0) * params.taux_plus_values_non_cotees


class impot_capitaux_mobiliers(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt total sur les revenus et profits de capitaux mobiliers"
    reference = "https://www.tax.gov.ma"  # CGI, article 73-II

    def formula(person, period, parameters):
        # Each leaf applies its own start guard. Summing the leaves rather than
        # the raw inputs prevents offsetting gains and losses from cancelling
        # out and slipping past the guard.
        return (
            person("impot_dividendes", period)
            + person("impot_interets", period)
            + person("impot_plus_values", period)
        )


class ir_brut(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Impôt brut sur le revenu selon le barème progressif annuel (articles 73-I et 247-XXXXVII)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 73-I et 247-XXXXVII

    def formula(person, period, parameters):
        if period.start.year < DEBUT_BAREME_IR:
            raise ValueError("The IR scale is only modelled from 2007.")
        bareme = parameters(period).impot_revenu.bareme
        return bareme.calc(person("revenu_imposable_apres_deductions", period))


class deduction_charges_famille(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Déduction pour charges de famille (180 DH en 2007-2008, 360 DH de 2009 à 2024, 500 DH en 2025, 600 DH en 2026, 700 DH à partir de 2027, maximum 6 personnes)"
    reference = "https://www.tax.gov.ma"  # CGI, article 74

    def formula(person, period, parameters):
        montant = parameters(
            period
        ).impot_revenu.deductions.charges_famille.montant_par_personne
        maximum = parameters(
            period
        ).impot_revenu.deductions.charges_famille.nombre_maximum_personnes
        personnes = min_(person("nombre_personnes_a_charge", period), maximum)
        return personnes * montant


class impot_sur_le_revenu(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Impôt net sur le revenu à payer (impôt brut moins déductions, plancher à zéro)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 74

    def formula(person, period, parameters):
        brut = person("ir_brut", period)
        deduction = person("deduction_charges_famille", period)
        reduction_pensions = person("reduction_ir_pensions_regimes_base", period)
        apres_deduction = max_(brut - deduction - reduction_pensions, 0)
        # La retenue foncière est imputée sur l'impôt dû et le plancher à zéro
        # borne le crédit dans cette variable historique. L'excédent de retenue
        # salariale ou foncière non libératoire est restitué séparément par
        # `remboursement_retenues_ir` (CGI art. 241 bis-I ; page BO de
        # l'article point à vérifier). Avec l'option libératoire, les loyers
        # sont hors du barème et la retenue ne s'impute plus.
        retenue = where(
            person("option_foncier_liberatoire", period),
            0.0,
            person("retenue_fonciere", period),
        )
        # CGI art. 144-I-E : si la fraction d'IR correspondant au revenu
        # professionnel (RNR/RNS) est inférieure à la cotisation minimale,
        # l'excédent reste acquis au Trésor et s'ajoute à l'IR dû.
        complement_cm = person("complement_cotisation_minimale_ir", period)
        return max_(apres_deduction - retenue, 0) + complement_cm


class ir_prelevement_source_annuel(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = "Somme annuelle des douze retenues à la source mensuelles sur le salaire"
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        if period.start.year < DEBUT_RETENUE_MENSUELLE:
            raise ValueError("Monthly IR withholding is only modelled from 2007.")
        mois = period.get_subperiods(MONTH)
        return sum_(
            [person("ir_prelevement_source_mensuel", month) for month in mois],
            axis=0,
            dtype=float64,
        )


class impot_revenu_annuel_avant_retenues(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "IR annuel avant imputation des retenues à la source (impôt brut "
        "moins déduction pour charges de famille et réduction des pensions, "
        "plancher à zéro ; hors complément de cotisation minimale)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        brut = person("ir_brut", period)
        deduction = person("deduction_charges_famille", period)
        reduction_pensions = person("reduction_ir_pensions_regimes_base", period)
        return max_(brut - deduction - reduction_pensions, 0)


class retenue_fonciere_imputable(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Retenue à la source sur les revenus fonciers imputable sur l'IR "
        "(nulle lorsque l'option libératoire est exercée)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 160 bis

    def formula(person, period, parameters):
        return where(
            person("option_foncier_liberatoire", period),
            0.0,
            person("retenue_fonciere", period),
        )


class total_retenues_ir_imputables(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Total des retenues à la source imputables sur l'IR annuel "
        "(retenues salariales des douze mois et retenue foncière non "
        "libératoire)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        return max_(
            person("ir_prelevement_source_annuel", period)
            + person("retenue_fonciere_imputable", period),
            0,
        )


class credit_retenues_ir(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Crédit d'IR égal aux retenues à la source imputables, plafonné à "
        "l'impôt annuel dû avant retenues"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        return min_(
            person("impot_revenu_annuel_avant_retenues", period),
            person("total_retenues_ir_imputables", period),
        )


class remboursement_retenues_ir(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Remboursement automatique de l'excédent des retenues à la source "
        "imputables sur l'IR annuel"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        return max_(
            person("total_retenues_ir_imputables", period)
            - person("impot_revenu_annuel_avant_retenues", period),
            0,
        )


class solde_ir_annuel_apres_retenues(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Solde informatif d'IR annuel après toutes les retenues imputables, "
        "hors remboursement, plus le complément de cotisation minimale"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 241 bis-I (page BO à vérifier)

    def formula(person, period, parameters):
        solde_avant_cm = max_(
            person("impot_revenu_annuel_avant_retenues", period)
            - person("total_retenues_ir_imputables", period),
            0,
        )
        return solde_avant_cm + person("complement_cotisation_minimale_ir", period)


class salaire_brut_imposable_mensuel(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Rémunération brute imposable du mois (brut global moins éléments exonérés)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 56 à 58

    def formula(person, period, parameters):
        return (
            person("salaire_brut_global", period)
            - person("elements_exoneres", period)
            - person("indemnite_frais_professionnels", period)
        )


class frais_professionnels_mensuel(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Déduction forfaitaire mensuelle pour frais professionnels (article 59)"
    reference = "https://www.tax.gov.ma"  # CGI, article 59

    def formula(person, period, parameters):
        if period.start.year < DEBUT_FRAIS_PROFESSIONNELS:
            raise ValueError("The IR pipeline is only modelled from 2007.")
        params = parameters(period).impot_revenu.deductions.frais_professionnels
        # Art. 59-I: benefits in cash or in kind are outside the forfait base.
        base = person("salaire_brut_imposable_mensuel", period) - person(
            "avantages_en_nature", period
        )
        if period.start.year < DEBUT_FRAIS_PROFESSIONNELS_TAUX_MULTIPLES:
            taux = params.taux_2010_2022
        else:
            # Art. 59: the annual 78 000 DH switch is prorated to the month for
            # 2023–2026; from 2027 both rates are 45 %, so the switch has no
            # effect.
            taux = where(
                base <= params.seuil_taux_basse_remuneration / 12,
                params.taux_basse_remuneration,
                params.taux_haute_remuneration,
            )
        # The annual ceiling is prorated to the month.
        return min_(base * taux, params.plafond / 12)


class salaire_net_imposable_mensuel(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Salaire net imposable du mois (assiette du barème mensuel)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 58 et 59

    def formula(person, period, parameters):
        if period.start.year < DEBUT_RETENUE_MENSUELLE:
            raise ValueError("Monthly IR withholding is only modelled from 2007.")
        assiette = (
            person("salaire_brut_imposable_mensuel", period)
            - person("cotisations_sociales_salarie", period)
            - person("frais_professionnels_mensuel", period)
        )
        return max_(assiette, 0)


class ir_brut_mensuel(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Retenue à la source brute du mois selon le barème mensuel (articles 73-I et 247-XXXXVII)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 73-I et 247-XXXXVII

    def formula(person, period, parameters):
        bareme = parameters(period).impot_revenu.bareme_mensuel
        return bareme.calc(person("salaire_net_imposable_mensuel", period))


class deduction_charges_famille_mensuelle(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Déduction mensuelle pour charges de famille (article 74)"
    reference = "https://www.tax.gov.ma"  # CGI, article 74

    def formula(person, period, parameters):
        params = parameters(period).impot_revenu.deductions.charges_famille
        personnes = min_(
            person("nombre_personnes_a_charge", period.this_year),
            params.nombre_maximum_personnes,
        )
        # Art. 74 sets an annual amount; payroll applies one twelfth per month.
        return personnes * params.montant_par_personne / 12


class ir_prelevement_source_mensuel(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Retenue à la source mensuelle sur le salaire (impôt brut moins charges de famille, plancher à zéro)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 73-I et 74

    def formula(person, period, parameters):
        return max_(
            person("ir_brut_mensuel", period)
            - person("deduction_charges_famille_mensuelle", period),
            0,
        )


class salaire_net_a_payer(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Salaire net à payer du mois (brut moins cotisations salariales et retenue à la source)"
    reference = "https://www.tax.gov.ma"  # CGI, articles 56 à 74

    def formula(person, period, parameters):
        # Evaluate the withholding first so that a pre-2007 period raises the
        # pipeline's explicit ValueError.
        withholding = person("ir_prelevement_source_mensuel", period)
        return max_(
            person("salaire_brut", period)
            - person("cotisations_sociales_salarie", period)
            - withholding,
            0,
        )


class impot_sur_le_revenu_menage(Variable):
    value_type = float
    entity = Household
    definition_period = YEAR
    unit = "currency-MAD"
    label = (
        "Impôt sur le revenu du ménage (impôts individuels, régimes "
        "professionnels, capitaux, option foncière et plus-values)"
    )
    reference = "https://www.tax.gov.ma"  # CGI, article 25

    def formula(household, period, parameters):
        return (
            household.sum(household.members("impot_sur_le_revenu", period))
            + household.sum(household.members("impot_capitaux_mobiliers", period))
            + household.sum(household.members("impot_regimes_professionnels", period))
            + household.sum(household.members("impot_foncier_liberatoire", period))
            + household.sum(household.members("impot_plus_value_immobiliere", period))
            + household.sum(household.members("impot_capitaux_etrangers", period))
        )
