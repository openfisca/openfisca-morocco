"""Code du travail — primes, indemnités et temps de travail.

Règles encodées à partir de la Loi n° 65-99 portant Code du travail
(BO n° 5167 du 8 décembre 2003, complété par le BO n° 5210). Le Code est entré
en vigueur le 8 juin 2004, six mois après sa publication (article 589) ; le
modèle commence en juillet 2004, premier mois complet et début de la série des
salaires minima SMIG/SMAG :

- article 350 : prime d'ancienneté de 5 % après deux ans, 10 % après cinq ans,
  15 % après douze ans, 20 % après vingt ans et 25 % après vingt-cinq ans ;
- article 353 : assiette de la prime (salaire, accessoires et majorations pour
  heures supplémentaires, hors éléments exclus) ;
- articles 52, 53, 55, 56, 57 et 58 : indemnité de licenciement après six mois
  d'ancienneté, à raison de 96, 144, 192 ou 240 heures de salaire par année ou
  fraction d'année selon la tranche, calculée sur la moyenne des salaires des
  cinquante-deux semaines précédant la rupture (approximée par les douze mois
  précédents), avec un plancher au salaire minimum légal et une majoration de
  100 % pour les délégués des salariés et représentants syndicaux licenciés
  pendant leur mandat ;
- articles 41, 43, 51, 59, 60, 61 et décret n° 2-04-469 : indemnité de préavis
  (délais de 8 jours à 3 mois), dommages-intérêts pour licenciement abusif
  (1,5 mois de salaire par année ou fraction, plafond 36 mois), exclusion de
  l'article 60 pour les salariés pouvant prétendre à une pension de vieillesse
  à l'âge de la retraite, exclusion de l'article 61 en cas de faute grave.
  L'indemnité de perte d'emploi de l'article 59 est servie par la CNSS
  (loi n° 03-14) et modélisée dans `indemnite_perte_emploi.py` : elle n'est pas
  dupliquée ici ;
- articles 356 à 358 : salaire minimum légal ; le SMIG non agricole est fixé
  par décret et calculé sur 191 heures par mois ; le SMAG agricole est un
  salaire journalier en espèces (hors avantages en nature, art. 357) converti
  sur 26 jours ouvrables ; le travail à temps partiel n'étant pas réglementé
  par le Code du travail, le prorata du minimum légal utilise les heures ou
  jours réellement travaillés (choix de modélisation fondé sur l'article 358) ;
- articles 196 à 202 : heures supplémentaires, majorées de 25 % ou 50 % selon
  l'horaire et portées à 50 % ou 100 % le jour du repos hebdomadaire, avec des
  bandes horaires propres à l'agriculture (5 h–20 h / 20 h–5 h) et un plafond
  annuel qui plafonne la rémunération des heures retenues ;
- décret n° 2-04-570 : plafond annuel de 80 heures supplémentaires, porté à
  100 heures après consultation des délégués des salariés ;
- articles 231 à 255 : congé annuel payé de un jour et demi par mois de
  service (deux jours avant dix-huit ans), majoré de un jour et demi par
  période de cinq années, dans la limite de trente jours ; suivi des jours
  pris, indemnité de congé (arts. 249–250) et compensation du solde à la fin
  du contrat (arts. 252 et 254) ;
- articles 351 et 352 : ancienneté reconstruite depuis `date_embauche`, à
  laquelle s'ajoutent les périodes assimilées saisies par l'appelant.

L'assiette de la prime est l'entrée `salaire_de_base` : l'appelant y agrège
les éléments retenus par l'article 353. `salaire_brut_global` est ensuite
recalculé comme `salaire_de_base + prime_anciennete_legale` lorsque
l'utilisateur ne fournit pas directement `salaire_brut_global`.

L'indemnité de licenciement utilise la moyenne des salaires des douze mois
précédant le mois de rupture comme approximation des cinquante-deux semaines
de l'article 55, sur l'assiette de l'article 57 (`assiette_indemnite_licenciement`,
qui retire les avantages en nature et les remboursements de frais sauf saisie
directe) et avec un plancher au salaire minimum légal (art. 56).
"""

from datetime import date

from numpy import (
    ceil,
    datetime64,
    floor,
    maximum as max_,
    minimum as min_,
    sum as sum_,
    where,
)
from openfisca_core.holders import set_input_divide_by_period
from openfisca_core.periods import ETERNITY, MONTH, YEAR
from openfisca_core.variables import Variable

from openfisca_morocco.debuts_modelisation import (
    DEBUT_CODE_TRAVAIL,
    DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES,
    DEBUT_PREAVIS,
)
from openfisca_morocco.entities import Person

_CODE_DU_TRAVAIL = "https://www.sgg.gov.ma/BO/bo_ar/2003/BO_5167_ar.pdf"
_DECRET_HEURES_SUPPLEMENTAIRES = "https://www.sgg.gov.ma/BO/bo_fr/2005/BO_5280_fr.pdf"
_DECRET_PREAVIS = "https://www.sgg.gov.ma/BO/bo_fr/2005/BO_5280_fr.pdf"

# Salaries are stored as float32. An annual amount divided by twelve can land
# a fraction below the exact centime (for example, 3,266.0998 for 3,266.10), so
# the compliance check allows half a centime and stays at the published centime.
_CENTIME_TOLERANCE = 0.005

# Date sentinelle d'une date d'embauche non renseignée (même convention que
# les dates de constitution d'entreprise).
_DATE_SENTINELLE = date(1970, 1, 1)


def _check_labor_period(period):
    """The Code du travail and the SMIG/SMAG series are modelled from July 2004.

    The Code entered into force on 8 June 2004, six months after its
    publication (article 589, BO n° 5167); July 2004 is the first full month
    and the start of the SMIG/SMAG series.
    """
    if (period.start.year, period.start.month) < DEBUT_CODE_TRAVAIL:
        raise ValueError("The Code du travail is only modelled from July 2004.")


def _check_preavis_period(period):
    """Notice periods are modelled from January 2005 (décret n° 2-04-469).

    The decree has no express entry-into-force article; January 2005 is a
    modelling choice aligned on décret n° 2-04-570.
    """
    if (period.start.year, period.start.month) < DEBUT_PREAVIS:
        raise ValueError("Notice periods are only modelled from January 2005.")


def _part_heures_supplementaires_retenues(person, period):
    """Share of the month's overtime kept within the annual statutory cap."""
    heures = person("heures_supplementaires_mensuelles", period)
    retenues = person("heures_supplementaires_retenues", period)
    return where(heures > 0, retenues / max_(heures, 1e-9), 0.0)


class salaire_de_base(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Salaire de base mensuel servant d'assiette à la prime d'ancienneté "
        "(articles 350 et 353)"
    )
    reference = _CODE_DU_TRAVAIL

    # Entrée : l'appelant agrège les éléments retenus par l'article 353.


class date_embauche(Variable):
    value_type = date
    entity = Person
    definition_period = ETERNITY
    default_value = _DATE_SENTINELLE
    label = (
        "Date d'embauche dans l'entreprise, point de départ de l'ancienneté "
        "reconstruite (articles 351 et 352 ; 1er janvier 1970 = non renseignée)"
    )
    reference = _CODE_DU_TRAVAIL


class periodes_assimilees_anciennete_annees(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    default_value = 0.0
    unit = "year"
    label = (
        "Périodes assimilées à du travail effectif pour l'ancienneté "
        "(articles 351 et 352) et, le cas échéant, services antérieurs non "
        "contigus, hors périodes déjà indemnisées par une indemnité de "
        "licenciement antérieure"
    )
    reference = _CODE_DU_TRAVAIL

    # Entrée : l'appelant saisit les périodes que la date d'embauche ne permet
    # pas de reconstituer (congés payés, suspension du contrat, fermeture
    # temporaire, services antérieurs chez le même employeur, etc.). Une saisie
    # directe de `anciennete_annees` reste prioritaire sur ce calcul.


class anciennete_annees(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "year"
    label = (
        "Ancienneté du salarié dans la même entreprise, en années "
        "(une fraction d'année est acceptée)"
    )
    reference = _CODE_DU_TRAVAIL

    # Entrée ou formule : l'ancienneté peut être saisie directement ; à défaut
    # elle est reconstruite depuis `date_embauche`, en mois complets, majorée
    # des périodes assimilées des articles 351 et 352.

    def formula(person, period, parameters):
        _check_labor_period(period)
        embauche = person("date_embauche", period)
        renseignee = embauche != datetime64(_DATE_SENTINELLE)
        mois = (
            datetime64(period.start.date, "M") - embauche.astype("datetime64[M]")
        ).astype(int)
        anciennete_date = where(renseignee, max_(mois, 0) / 12.0, 0.0)
        return max_(
            anciennete_date
            + max_(person("periodes_assimilees_anciennete_annees", period), 0.0),
            0.0,
        )


class prime_anciennete_legale(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Prime d'ancienneté légale mensuelle (article 350)"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.prime_anciennete
        anciennete = person("anciennete_annees", period)
        # Paliers, pas taux marginaux : le taux le plus élevé atteint s'applique
        # à toute l'assiette.
        taux = where(
            anciennete >= params.seuil_25_ans,
            params.taux_25_ans,
            where(
                anciennete >= params.seuil_20_ans,
                params.taux_20_ans,
                where(
                    anciennete >= params.seuil_12_ans,
                    params.taux_12_ans,
                    where(
                        anciennete >= params.seuil_5_ans,
                        params.taux_5_ans,
                        where(
                            anciennete >= params.seuil_2_ans,
                            params.taux_2_ans,
                            0.0,
                        ),
                    ),
                ),
            ),
        )
        return person("salaire_de_base", period) * taux


class licenciement_sans_faute(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    label = (
        "Licenciement prononcé pour un motif autre qu'une faute grave "
        "(articles 52 et 61)"
    )
    reference = _CODE_DU_TRAVAIL

    # Entrée ou formule : le motif du licenciement est une décision de
    # l'employeur, pas une donnée calculable. Si l'appelant ne fournit pas ce
    # drapeau mais qualifie le licenciement d'abusif, l'article 61 exclut la
    # faute grave : un licenciement abusif n'est pas une faute grave.

    def formula(person, period, parameters):
        return person("licenciement_abusif", period)


class representant_salaries_en_mandat(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Délégué des salariés ou représentant syndical dans l'entreprise, "
        "licencié pendant son mandat (article 58)"
    )
    reference = _CODE_DU_TRAVAIL


class assiette_indemnite_licenciement(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Assiette mensuelle de l'indemnité de licenciement : salaire et "
        "accessoires, hors avantages en nature et remboursements de frais "
        "(article 57)"
    )
    reference = _CODE_DU_TRAVAIL

    # Formule par défaut : salaire brut global moins avantages en nature et
    # indemnité de frais professionnels (art. 57 exclut les avantages en nature,
    # les remboursements de frais et les commissions/pourboires). Les autres
    # exclusions de l'article 57 (prime de sujétion, primes d'astreinte, etc.)
    # peuvent être retirées en saisissant directement cette assiette.

    def formula(person, period, parameters):
        _check_labor_period(period)
        brut = person("salaire_brut_global", period)
        avantages = max_(person("avantages_en_nature", period), 0.0)
        frais = max_(person("indemnite_frais_professionnels", period), 0.0)
        return max_(brut - avantages - frais, 0.0)


class salaire_moyen_52_semaines(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Salaire de référence de l'indemnité de licenciement : moyenne des "
        "douze mois précédant la rupture (approximation des 52 semaines de "
        "l'article 55)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        embauche = person("date_embauche", period)
        renseignee = embauche != datetime64(_DATE_SENTINELLE)
        mois_embauche = embauche.astype("datetime64[M]")
        total = 0.0
        nombre = 0.0
        for decalage in range(1, 13):
            mois = period.first_month.offset(-decalage, MONTH)
            if (mois.start.year, mois.start.month) < DEBUT_CODE_TRAVAIL:
                continue
            # Si la date d'embauche est connue, les mois antérieurs à
            # l'embauche ne sont pas comptés dans la moyenne ; sinon les douze
            # mois complets le sont (avec un repli sur le mois courant quand
            # aucun historique de paie n'est renseigné).
            mois_date = datetime64(mois.start.date, "M")
            retenu = ~renseignee | (mois_date >= mois_embauche)
            valeur = max_(person("assiette_indemnite_licenciement", mois), 0.0)
            total = total + where(retenu, valeur, 0.0)
            nombre = nombre + retenu.astype(float)
        courant = max_(person("assiette_indemnite_licenciement", period), 0.0)
        return where(total > 0, total / max_(nombre, 1.0), courant)


class indemnite_licenciement_legale(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Indemnité légale de licenciement (articles 52, 53, 55–58)"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(
            period
        ).marche_travail.rupture_contrat.indemnite_licenciement
        smig = parameters(period).marche_travail.smig
        smag = parameters(period).marche_travail.smag
        anciennete = person("anciennete_annees", period)
        eligible = (anciennete >= params.anciennete_minimale_mois / 12) & person(
            "licenciement_sans_faute", period
        )
        # « Pour chaque année ou fraction d'année » : une fraction compte pour
        # une année entière.
        annees = ceil(anciennete)
        heures = (
            params.heures_par_annee_1_5 * min_(annees, 5)
            + params.heures_par_annee_6_10 * min_(max_(annees - 5, 0), 5)
            + params.heures_par_annee_11_15 * min_(max_(annees - 10, 0), 5)
            + params.heures_par_annee_16_plus * max_(annees - 15, 0)
        )
        est_agricole = person("secteur_agricole", period)
        heures_saisies = max_(person("heures_travail_mensuelles", period), 0.0)
        jours_saisis = max_(person("jours_travail_mensuels", period), 0.0)
        heures_base = where(
            est_agricole, smag.heures_mensuelles, smig.heures_mensuelles
        )
        heures_travaillees = where(
            est_agricole,
            where(
                jours_saisis > 0,
                min_(jours_saisis, smag.jours_mensuels)
                / smag.jours_mensuels
                * heures_base,
                heures_base,
            ),
            where(
                heures_saisies > 0,
                min_(heures_saisies, heures_base),
                heures_base,
            ),
        )
        # Art. 55 : moyenne des salaires des 52 semaines précédentes,
        # approximée par les douze mois précédents. Art. 56 : plancher au
        # salaire minimum légal, qui est le SMAG en agriculture et qui est
        # proraté au temps partiel avec le même choix de modélisation que la
        # conformité SMIG/SMAG (art. 358).
        minimum_mensuel = where(
            est_agricole,
            smag.smag_journalier
            * where(
                jours_saisis > 0,
                min_(jours_saisis, smag.jours_mensuels),
                smag.jours_mensuels,
            ),
            smig.smig_horaire
            * where(
                heures_saisies > 0,
                min_(heures_saisies, smig.heures_mensuelles),
                smig.heures_mensuelles,
            ),
        )
        salaire_reference = max_(
            person("salaire_moyen_52_semaines", period), minimum_mensuel
        )
        salaire_horaire = salaire_reference / max_(heures_travaillees, 1e-9)
        # Art. 58 : majoration de 100 % pour les délégués des salariés et
        # représentants syndicaux licenciés pendant leur mandat.
        majoration_representant = where(
            person("representant_salaries_en_mandat", period),
            params.majoration_representant_salaries,
            0.0,
        )
        return where(
            eligible,
            heures * salaire_horaire * (1.0 + majoration_representant),
            0.0,
        )


class salarie_cadre(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Salarié cadre ou assimilé au sens du décret n° 2-04-469 "
        "(délais de préavis de l'article 1er)"
    )
    reference = _DECRET_PREAVIS


class preavis_respecte(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = True
    label = (
        "Préavis exécuté (ou indemnité compensatrice déjà réglée) ; faux = "
        "préavis non exécuté ouvrant l'indemnité de l'article 51"
    )
    reference = _CODE_DU_TRAVAIL


class licenciement_abusif(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = "Licenciement reconnu abusif par le juge (article 41)"
    reference = _CODE_DU_TRAVAIL


class droit_pension_vieillesse_art526(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Salarié pouvant prétendre à une pension de vieillesse à l'âge de la "
        "retraite (article 526), au sens de l'exclusion de l'article 60"
    )
    reference = _CODE_DU_TRAVAIL


class regime_plus_favorable_art60(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Contrat de travail, convention collective ou règlement intérieur "
        "prévoyant des dispositions plus favorables que l'article 60"
    )
    reference = _CODE_DU_TRAVAIL


class exclusion_article_60(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    label = (
        "Exclusion des indemnités de l'article 59 (dommages-intérêts, "
        "indemnité de préavis) prévue par l'article 60"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        return person("droit_pension_vieillesse_art526", period) & ~person(
            "regime_plus_favorable_art60", period
        )


class indemnite_preavis(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Indemnité compensatrice de préavis (articles 43 et 51 ; décret n° 2-04-469)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_preavis_period(period)
        params = parameters(period).marche_travail.rupture_contrat.preavis
        jours_mensuels = parameters(
            period
        ).marche_travail.temps_travail.conge_paye.jours_mensuels
        anciennete = max_(person("anciennete_annees", period), 0.0)
        cadre = person("salarie_cadre", period)
        moins_1_an = anciennete < 1
        jusqu_a_5_ans = (anciennete >= 1) & (anciennete <= 5)
        duree_mois = where(
            cadre,
            where(
                moins_1_an,
                params.cadre_moins_1_an,
                where(
                    jusqu_a_5_ans,
                    params.cadre_1_5_ans,
                    params.cadre_plus_5_ans,
                ),
            ),
            where(
                moins_1_an,
                0.0,
                where(
                    jusqu_a_5_ans,
                    params.employe_1_5_ans,
                    params.employe_plus_5_ans,
                ),
            ),
        )
        duree_jours_en_mois = where(
            ~cadre & moins_1_an,
            params.employe_moins_1_an / jours_mensuels,
            0.0,
        )
        duree_mois_totale = duree_mois + duree_jours_en_mois
        eligible = (
            person("licenciement_sans_faute", period)
            & ~person("preavis_respecte", period)
            & ~person("exclusion_article_60", period)
        )
        return where(
            eligible,
            duree_mois_totale * max_(person("salaire_brut_global", period), 0.0),
            0.0,
        )


class dommages_interets_licenciement_abusif(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Dommages-intérêts pour licenciement abusif : 1,5 mois de salaire par "
        "année ou fraction, plafonnés à 36 mois (article 41)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.rupture_contrat.dommages_interets
        anciennete = max_(person("anciennete_annees", period), 0.0)
        annees = ceil(anciennete)
        mois = min_(annees * params.mois_par_annee, params.plafond_mois)
        eligible = (
            person("licenciement_abusif", period)
            & person("licenciement_sans_faute", period)
            & ~person("exclusion_article_60", period)
        )
        return where(
            eligible,
            mois * max_(person("salaire_brut_global", period), 0.0),
            0.0,
        )


class heures_travail_mensuelles(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    default_value = 0.0
    label = (
        "Heures de travail mensuelles d'un salarié à temps partiel dans les "
        "activités non agricoles (0 = temps plein de 191 heures ; prorata du "
        "SMIG fondé sur l'article 358, choix de modélisation)"
    )
    reference = _CODE_DU_TRAVAIL


class jours_travail_mensuels(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "day"
    default_value = 0.0
    label = (
        "Jours de travail mensuels d'un salarié à temps partiel dans les "
        "activités agricoles (0 = temps plein de 26 jours ; prorata du SMAG "
        "fondé sur l'article 358, choix de modélisation)"
    )
    reference = _CODE_DU_TRAVAIL


class salaire_conforme_smig(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    label = (
        "Le salaire brut global atteint-il le SMIG horaire proraté au temps "
        "partiel ? (articles 356 et 358)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        smig = parameters(period).marche_travail.smig
        heures = person("heures_travail_mensuelles", period)
        heures_retenues = where(
            heures > 0, min_(heures, smig.heures_mensuelles), smig.heures_mensuelles
        )
        minimum = smig.smig_horaire * heures_retenues
        return person("salaire_brut_global", period) >= (minimum - _CENTIME_TOLERANCE)


class secteur_agricole(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Salarié relevant du secteur agricole (SMAG applicable au lieu du SMIG, "
        "Code du travail art. 356–358 et Décret n° 2-08-358 art. 2)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2004/bo_5210_fr.pdf#page=40"


class salaire_conforme_smag(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    label = (
        "Le salaire en espèces atteint-il le SMAG journalier proraté au temps "
        "partiel (hors avantages en nature) ? (articles 356 à 358)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2004/bo_5210_fr.pdf#page=40"

    def formula(person, period, parameters):
        _check_labor_period(period)
        smag = parameters(period).marche_travail.smag
        # Art. 357 du Code du travail : dans les activités agricoles, les
        # avantages en nature ne sont pas pris en compte pour le calcul du
        # salaire minimum légal.
        salaire_especes = person("salaire_brut_global", period) - max_(
            person("avantages_en_nature", period), 0
        )
        jours = person("jours_travail_mensuels", period)
        jours_retenus = where(
            jours > 0, min_(jours, smag.jours_mensuels), smag.jours_mensuels
        )
        minimum = smag.smag_journalier * jours_retenus
        return salaire_especes >= (minimum - _CENTIME_TOLERANCE)


# --- Heures supplémentaires (articles 196 à 202, décret n° 2-04-570) ---------


class assiette_heures_supplementaires(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Assiette mensuelle des heures supplémentaires : salaire et accessoires, "
        "hors allocations familiales, pourboires et remboursements de frais "
        "(article 202)"
    )
    reference = _CODE_DU_TRAVAIL

    # Entrée : l'appelant agrège les éléments retenus par l'article 202.


class heures_supplementaires_jour(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires de jour, hors repos hebdomadaire : 6 h–21 h en "
        "non agricole, 5 h–20 h en agriculture (article 201)"
    )
    reference = _CODE_DU_TRAVAIL


class heures_supplementaires_nuit(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires de nuit, hors repos hebdomadaire : 21 h–6 h en "
        "non agricole, 20 h–5 h en agriculture (article 201)"
    )
    reference = _CODE_DU_TRAVAIL


class heures_supplementaires_repos_jour(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires de jour le jour du repos hebdomadaire : "
        "6 h–21 h en non agricole, 5 h–20 h en agriculture (article 201)"
    )
    reference = _CODE_DU_TRAVAIL


class heures_supplementaires_repos_nuit(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires de nuit le jour du repos hebdomadaire : "
        "21 h–6 h en non agricole, 20 h–5 h en agriculture (article 201)"
    )
    reference = _CODE_DU_TRAVAIL


class heures_supplementaires_mensuelles(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = "Total des heures supplémentaires déclarées pour le mois"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        return (
            max_(person("heures_supplementaires_jour", period), 0.0)
            + max_(person("heures_supplementaires_nuit", period), 0.0)
            + max_(person("heures_supplementaires_repos_jour", period), 0.0)
            + max_(person("heures_supplementaires_repos_nuit", period), 0.0)
        )


class heures_supplementaires_excedees(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires du mois dépassant le plafond annuel restant "
        "(décret n° 2-04-570, article 2)"
    )
    reference = _DECRET_HEURES_SUPPLEMENTAIRES

    def formula(person, period, parameters):
        _check_labor_period(period)
        heures = person("heures_supplementaires_mensuelles", period)
        if period.start.year < DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES:
            # Décret n° 2-04-570 is modelled from 2005; before that year no
            # annual cap is enforced (earlier regime: point à vérifier).
            return heures * 0.0
        params = parameters(period).marche_travail.temps_travail.heures_supplementaires
        annee = period.this_year
        accord = person("accord_delegues_heures_supplementaires", annee)
        plafond = where(
            accord,
            params.plafond_annuel_avec_accord,
            params.plafond_annuel,
        )
        heures_avant = 0.0
        for index_mois in range(period.start.month - 1):
            mois = annee.first_month.offset(index_mois, MONTH)
            heures_avant = heures_avant + person(
                "heures_supplementaires_mensuelles", mois
            )
        disponible = max_(plafond - heures_avant, 0.0)
        return max_(heures - disponible, 0.0)


class heures_supplementaires_retenues(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "hour"
    label = (
        "Heures supplémentaires du mois retenues dans le plafond annuel et "
        "rémunérées (décret n° 2-04-570, article 2)"
    )
    reference = _DECRET_HEURES_SUPPLEMENTAIRES

    def formula(person, period, parameters):
        _check_labor_period(period)
        return max_(
            person("heures_supplementaires_mensuelles", period)
            - person("heures_supplementaires_excedees", period),
            0.0,
        )


class taux_horaire_heures_supplementaires(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Taux horaire des heures supplémentaires : assiette de l'article 202 "
        "divisée par 191 h (non agricole) ou 208 h (agricole)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        # Article 238 : 191 heures par mois dans les activités non agricoles,
        # 208 heures dans les activités agricoles.
        smig = parameters(period).marche_travail.smig
        smag = parameters(period).marche_travail.smag
        est_agricole = person("secteur_agricole", period)
        heures_mensuelles = where(
            est_agricole, smag.heures_mensuelles, smig.heures_mensuelles
        )
        return person("assiette_heures_supplementaires", period) / heures_mensuelles


class majoration_heures_supplementaires(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Majoration légale des heures supplémentaires retenues du mois (article 201)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.temps_travail.heures_supplementaires
        est_agricole = person("secteur_agricole", period)
        majoration_jour = where(
            est_agricole, params.majoration_agricole_jour, params.majoration_jour
        )
        majoration_nuit = where(
            est_agricole, params.majoration_agricole_nuit, params.majoration_nuit
        )
        majoration_repos_jour = where(
            est_agricole,
            params.majoration_agricole_repos_jour,
            params.majoration_repos_jour,
        )
        majoration_repos_nuit = where(
            est_agricole,
            params.majoration_agricole_repos_nuit,
            params.majoration_repos_nuit,
        )
        taux = person("taux_horaire_heures_supplementaires", period)
        part_retenue = _part_heures_supplementaires_retenues(person, period)
        heures_jour = max_(person("heures_supplementaires_jour", period), 0.0)
        heures_nuit = max_(person("heures_supplementaires_nuit", period), 0.0)
        heures_repos_jour = max_(
            person("heures_supplementaires_repos_jour", period), 0.0
        )
        heures_repos_nuit = max_(
            person("heures_supplementaires_repos_nuit", period), 0.0
        )
        return (
            taux
            * part_retenue
            * (
                heures_jour * majoration_jour
                + heures_nuit * majoration_nuit
                + heures_repos_jour * majoration_repos_jour
                + heures_repos_nuit * majoration_repos_nuit
            )
        )


class remuneration_heures_supplementaires(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Rémunération des heures supplémentaires retenues : heures au taux "
        "normal plus majoration (articles 201 et 202)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        heures_retenues = person("heures_supplementaires_retenues", period)
        return heures_retenues * person(
            "taux_horaire_heures_supplementaires", period
        ) + person("majoration_heures_supplementaires", period)


class accord_delegues_heures_supplementaires(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    label = (
        "Accord des délégués des salariés pour porter le plafond annuel "
        "d'heures supplémentaires à 100 heures (décret n° 2-04-570, article 2)"
    )
    reference = _DECRET_HEURES_SUPPLEMENTAIRES


class heures_supplementaires_annuelles(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "hour"
    label = "Total annuel des heures supplémentaires effectuées"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        if period.start.year < DEBUT_CODE_TRAVAIL[0]:
            raise ValueError("The Code du travail is only modelled from July 2004.")
        mois = period.get_subperiods(MONTH)
        if period.start.year == DEBUT_CODE_TRAVAIL[0]:
            mois = [
                m for m in mois if (m.start.year, m.start.month) >= DEBUT_CODE_TRAVAIL
            ]
        return sum_(
            [max_(person("heures_supplementaires_mensuelles", m), 0.0) for m in mois],
            axis=0,
            dtype=float,
        )


class heures_supplementaires_conformes(Variable):
    value_type = bool
    entity = Person
    definition_period = YEAR
    label = (
        "Le total annuel des heures supplémentaires respecte-t-il le plafond "
        "légal de 80 heures, porté à 100 heures avec l'accord des délégués ?"
    )
    reference = _DECRET_HEURES_SUPPLEMENTAIRES

    def formula(person, period, parameters):
        if period.start.year < DEBUT_PLAFOND_HEURES_SUPPLEMENTAIRES:
            # No annual cap is enforced before 2005 (see excedees).
            return person("heures_supplementaires_annuelles", period) >= 0
        params = parameters(period).marche_travail.temps_travail.heures_supplementaires
        plafond = where(
            person("accord_delegues_heures_supplementaires", period),
            params.plafond_annuel_avec_accord,
            params.plafond_annuel,
        )
        return person("heures_supplementaires_annuelles", period) <= plafond


# --- Congé annuel payé (articles 231 à 255) ---------------------------------

# Article 231 : le taux majoré s'applique aux salariés âgés de moins de
# dix-huit ans.
_AGE_MINEUR = 18


def _jours_conges_annuels(anciennete, age, params):
    """Annual paid-leave entitlement for complete service (arts. 231-232)."""
    jours_par_mois = where(
        age < _AGE_MINEUR, params.jours_par_mois_mineur, params.jours_par_mois
    )
    droits = (
        12 * jours_par_mois
        + floor(anciennete / params.annees_par_periode_supplementaire)
        * params.jours_supplementaires_par_periode
    )
    return where(
        anciennete >= params.mois_ouverture_droit / 12,
        min_(droits, params.plafond_jours),
        0.0,
    )


class conges_jours_acquis(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "day"
    label = (
        "Jours de congé annuel payé acquis pour une année de service "
        "(articles 231 et 232)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.temps_travail.conge_paye
        # L'ancienneté et l'âge sont appréciés au premier mois de l'année de
        # congé ; l'année de service est supposée complète.
        debut = period.first_month
        anciennete = person("anciennete_annees", debut)
        age = person("age", debut)
        return _jours_conges_annuels(anciennete, age, params)


class jours_conges_pris(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    default_value = 0.0
    unit = "day"
    label = "Jours de congé annuel payé effectivement pris au cours du mois"
    reference = _CODE_DU_TRAVAIL


class jours_conges_pris_annee(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "day"
    label = "Jours de congé annuel payé pris au cours de l'année"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        mois = period.get_subperiods(MONTH)
        return sum_(
            [max_(person("jours_conges_pris", m), 0.0) for m in mois],
            axis=0,
            dtype=float,
        )


class conges_jours_restants(Variable):
    value_type = float
    entity = Person
    definition_period = YEAR
    unit = "day"
    label = "Jours de congé annuel payé acquis non encore pris"
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        return max_(
            person("conges_jours_acquis", period)
            - person("jours_conges_pris_annee", period),
            0.0,
        )


class assiette_indemnite_conges_payes(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Rémunération mensuelle servant de base à l'indemnité de congé : "
        "salaire et accessoires, matériels ou en nature, hors remboursements "
        "de frais (articles 249 et 250)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        return max_(
            person("salaire_brut_global", period)
            - max_(person("indemnite_frais_professionnels", period), 0.0),
            0.0,
        )


class indemnite_conges_payes(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Indemnité de congé payé du mois : jours pris × rémunération "
        "journalière (articles 238, 249 et 250)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.temps_travail.conge_paye
        jours = max_(person("jours_conges_pris", period), 0.0)
        return (
            jours
            * person("assiette_indemnite_conges_payes", period)
            / params.jours_mensuels
        )


class fin_contrat(Variable):
    value_type = bool
    entity = Person
    definition_period = MONTH
    default_value = False
    label = (
        "Le contrat de travail prend fin au cours du mois, quelle qu'en soit "
        "la cause (articles 252 et 254)"
    )
    reference = _CODE_DU_TRAVAIL


class indemnite_conges_payes_solde_contrat(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Indemnité compensatrice des congés payés non pris à la fin du contrat "
        "(articles 252 et 254)"
    )
    reference = _CODE_DU_TRAVAIL

    def formula(person, period, parameters):
        _check_labor_period(period)
        params = parameters(period).marche_travail.temps_travail.conge_paye
        anciennete = max_(person("anciennete_annees", period), 0.0)
        age = person("age", period)
        jours_par_mois = where(
            age < _AGE_MINEUR, params.jours_par_mois_mineur, params.jours_par_mois
        )
        # Art. 251 : toute fraction du mois d'embauche compte comme un mois
        # entier. Sans date d'embauche renseignée, l'ancienneté saisie en
        # années est convertie en mois complets.
        embauche = person("date_embauche", period)
        renseignee = embauche != datetime64(_DATE_SENTINELLE)
        mois_depuis_embauche = (
            datetime64(period.start.date, "M") - embauche.astype("datetime64[M]")
        ).astype(int)
        mois_travailles = where(
            renseignee,
            max_(mois_depuis_embauche + 1, 0),
            max_(floor(anciennete * 12), 0),
        )
        # L'année de congé est l'année civile : seuls les mois de l'année en
        # cours avant la rupture ouvrent un droit au titre de cette année. La
        # fraction du mois d'embauche compte pour un mois entier (art. 251).
        mois_annee = where(
            renseignee,
            min_(mois_travailles, float(period.start.month)),
            float(period.start.month),
        )
        jours_pris = person("jours_conges_pris_annee", period.this_year)
        # Art. 252 : indemnité à la rupture à raison de 1,5 (ou 2) jours par
        # mois de travail effectif, après au moins un mois de travail.
        jours_art_252 = max_(
            mois_travailles * jours_par_mois - jours_pris,
            0.0,
        )
        # Art. 231 : au-delà de six mois de service, le droit annuel est
        # proratisé aux mois de l'année de congé en cours ; le solde non pris
        # est dû à la rupture (arts. 251 et 252). Les reports d'années
        # antérieures ne sont pas reconstitués. Le droit annuel est apprécié
        # avec l'ancienneté du mois de rupture pour rester cohérent avec une
        # saisie mensuelle de l'ancienneté.
        jours_annuels = _jours_conges_annuels(anciennete, age, params)
        solde_annuel = max_(
            jours_annuels * mois_annee / 12.0 - jours_pris,
            0.0,
        )
        jours_dus = where(jours_annuels > 0, solde_annuel, jours_art_252)
        eligible = person("fin_contrat", period) & (
            mois_travailles >= params.mois_minimum_compensation
        )
        return where(
            eligible,
            jours_dus
            * person("assiette_indemnite_conges_payes", period)
            / params.jours_mensuels,
            0.0,
        )
