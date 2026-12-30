"""Cotisations sociales obligatoires (CNSS, AMO) et charges patronales.

Pipeline encodé à partir des textes officiels (Bulletin officiel)
et des textes législatifs et réglementaires suivants :
- Dahir n° 1-59-148 du 31 décembre 1959 (BO n° 2465) et décrets n° 2-60-312
  (BO n° 2495), n° 1008-65 (BO n° 2778), n° 2-72-543 (BO n° 3140) et n° 2-78-623
  (BO n° 3469) : historique du taux patronal allocations familiales (1961-2001,
  paramètres seuls ; plafond de 1961-1965 et taux transitoire de 9 % (1961-1962)
  non modélisés)
- Dahir portant loi n° 1-72-184 du 27 juillet 1972 relatif au régime de sécurité sociale
  (prestations familiales, court terme, long terme)
- Décret n° 2-01-2723 du 12 mars 2002 (BO n° 4988) fixant le plafond des rémunérations soumises
  à cotisation CNSS à 6 000 DH par mois
- Loi n° 03-14 et Décret n° 2-14-14 relatifs à l'indemnité pour perte d'emploi (IPE)
- Loi n° 30-97 relative à la taxe de formation professionnelle (TFP, 1,60 % patronale)
- Loi n° 65-00 portant Code de la Couverture Médicale de Base (art. 106, 107,
  113 et 147 : assiette, taux fixé par décret, charge patronale exclusive et
  entrée en vigueur)
- Décret n° 2-05-734 du 18 juillet 2005, modifié par Décret n° 2-07-233 du
  28 juin 2007, Décret n° 2-11-464 du 6 septembre 2011 et Décret n° 2-14-707
  du 10 novembre 2014 (AMO : cotisation de base de 4 % répartie à parts égales
  en 2006 puis 4,52 % à compter de 2016 ; participation patronale de solidarité
  de 1 % en 2006, 1,5 % du 1er août 2007 au 31 décembre 2015 et 1,85 % à
  compter du 1er janvier 2016 ; cotisation des pensionnés CNSS de 4 % puis
  4,52 % depuis 2016, avec seuils et règle des pensions de réversion)
- Décret n° 2-05-735 du 18 juillet 2005 (BO n° 5344 du 18 août 2005), art. 2 :
  AMO des pensionnés du secteur public géré par la CNOPS, 2,5 % avec minimum
  mensuel de 70 DH et plafond mensuel de 400 DH ; seule la pension RCAR est
  modélisée, la CMR ne l'est pas

Toutes les cotisations sociales sont calculées pour des périodes MENSUELLES (MONTH),
conformément à la périodicité de paie et de déclaration légale au Maroc.
"""

from numpy import clip, maximum as max_, minimum as min_, where
from openfisca_core.holders import set_input_divide_by_period
from openfisca_core.periods import MONTH
from openfisca_core.variables import Variable

from openfisca_morocco.entities import Person


class salaire_brut(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    set_input = set_input_divide_by_period
    unit = "currency-MAD"
    label = (
        "Rémunération brute mensuelle soumise à cotisations sociales, y compris "
        "indemnités, primes et avantages en argent ou en nature"
    )
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184, art. 19
    )

    # Entrée : l'article 19 assied les cotisations sur l'ensemble des
    # rémunérations, y compris les indemnités, primes, gratifications et tous
    # autres avantages en argent ou en nature. Contrairement à l'IR, aucune
    # indemnité de frais n'est écartée de cette assiette ; l'appelant y agrège
    # donc le brut complet, plafond appliqué ensuite par les formules.


class cotisation_cnss_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = (
        "Cotisation CNSS salariale mensuelle plafonnée (court terme, long terme, IPE)"
    )
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184, art. 19 ; Décret 2-01-2723 ; Loi 03-14

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        plafond = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.cnss.plafond_mensuel
        base_plafonnee = min_(base, plafond)
        taux = (
            parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.court_terme.salarie
            + parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.long_terme.salarie
            + parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.indemnite_perte_emploi.salarie
        )
        return base_plafonnee * taux


class cotisation_amo_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO salariale mensuelle sans plafond"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_5058_fr.pdf#page=19"  # Loi 65-00, art. 106, 107 et 147 ; Décrets 2-05-734, 2-07-233 et 2-14-707

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        taux = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.amo.base.salarie
        return base * taux


class cotisations_sociales_salarie(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Total des cotisations sociales salariales mensuelles (CNSS + AMO)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("cotisation_cnss_salarie", period) + person(
            "cotisation_amo_salarie", period
        )


class cotisation_cnss_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation CNSS patronale mensuelle (prestations familiales, court et long terme, TFP, IPE)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"  # Dahir 1-72-184 ; Décret 2-01-2723 ; Décret 2-08-359 (6,40 %) ; Décret 2-73-633 / 2-86-820 ; Loi 03-14

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        plafond = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.cnss.plafond_mensuel
        base_plafonnee = min_(base, plafond)
        taux_plafonne = (
            parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.court_terme.employeur
            + parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.long_terme.employeur
            + parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.indemnite_perte_emploi.employeur
        )
        taux_deplafonne = (
            parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.cnss.prestations_familiales.employeur
            + parameters(
                period
            ).prelevements_sociaux.autres.taxe_formation_professionnelle.employeur
        )
        return base_plafonnee * taux_plafonne + base * taux_deplafonne


class cotisation_amo_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO patronale mensuelle sans plafond (base + solidarité)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_5058_fr.pdf#page=19"  # Loi 65-00, art. 106, 107, 113 et 147 ; Décrets 2-05-734, 2-07-233 et 2-14-707

    def formula(person, period, parameters):
        base = person("salaire_brut", period)
        taux = (
            parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.amo.base.employeur
            + parameters(
                period
            ).prelevements_sociaux.cotisations_sociales.amo.solidarite.employeur
        )
        return base * taux


class cotisations_sociales_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Total des cotisations et contributions sociales patronales mensuelles"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("cotisation_cnss_employeur", period) + person(
            "cotisation_amo_employeur", period
        )


class cout_employeur(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Coût global employeur mensuel (salaire brut + cotisations patronales)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2002/bo_4988_fr.pdf"

    def formula(person, period, parameters):
        return person("salaire_brut", period) + person(
            "cotisations_sociales_employeur", period
        )


class cotisation_amo_pension_cnss(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle prélevée sur les pensions CNSS (à la charge du pensionné)"
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=6",  # Décret 2-05-734, art. 3 ; Loi 65-00, art. 107 et 112
        "https://www.sgg.gov.ma/BO/bo_fr/2007/bo_5548_fr.pdf#page=7",  # Décret 2-07-233, art. 1er
        "https://www.sgg.gov.ma/BO/bo_fr/2011/BO_5984_Fr.pdf#page=57",  # Décret 2-11-464, art. 1er
        "https://www.sgg.gov.ma/BO/bo_fr/2014/BO_6314_Fr.pdf#page=19",  # Décret 2-14-707, art. 1er et 2
    )

    # Taux × montant global des pensions de base CNSS (vieillesse, invalidité,
    # survivants, montants négatifs neutralisés), sans plancher ni plafond.
    # Du 1er janvier 2006 au 31 juillet 2007 : seuil de 1 289 DH hors
    # agriculture et de 910 DH en agriculture. Du 1er août 2007 au
    # 30 septembre 2011 : seuil unique de 500 DH (décret n° 2-07-233).
    # L'exonération de seuil des pensions de réversion et le seuil égal au
    # minimum mensuel CNSS (décret n° 2-11-464) s'appliquent à compter du
    # 1er octobre 2011 via `formula_2011_10_01`.
    def formula(person, period, parameters):
        params = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.amo.pensions.secteur_prive
        pensions = (
            max_(person("pension_vieillesse_cnss", period), 0.0)
            + max_(person("pension_invalidite_cnss", period), 0.0)
            + max_(person("pension_survivants_cnss", period), 0.0)
        )
        seuil = where(
            person("secteur_agricole", period),
            params.seuil_mensuel_agricole,
            params.seuil_mensuel,
        )
        return where(pensions >= seuil, params.taux * pensions, 0.0)

    def formula_2011_10_01(person, period, parameters):
        params = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.amo.pensions.secteur_prive
        seuil = parameters(period).retraite.cnss.minimum_mensuel
        pension_survivants = max_(person("pension_survivants_cnss", period), 0.0)
        pensions = (
            max_(person("pension_vieillesse_cnss", period), 0.0)
            + max_(person("pension_invalidite_cnss", period), 0.0)
            + pension_survivants
        )
        # Décret n° 2-11-464, art. 1er : cotisation due à partir du minimum
        # mensuel CNSS des pensions d'invalidité ou de vieillesse, et due sur
        # les pensions de réversion servies aux ayants cause qui continuent de
        # bénéficier de l'AMO de base, quel que soit leur montant. Faute de
        # variable modélisant la cessation de l'AMO, une pension de survivants
        # positive approxime cette condition. Le décret n° 2-14-707 (art. 1er
        # et 2) porte le taux à 4,52 % au 1er janvier 2016.
        return where(
            (pensions >= seuil) | (pension_survivants > 0),
            params.taux * pensions,
            0.0,
        )


class cotisation_amo_pension_rcar(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle prélevée sur la pension RCAR (à la charge du pensionné)"
    reference = "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=7"  # Décret 2-05-735, art. 2 ; Loi 65-00, art. 107 et 112

    # 2,5 % de la pension, bornée à 70 DH minimum et 400 DH maximum par mois.
    # Les pensions de la CMR ne sont pas modélisées : seule la pension RCAR
    # entre dans l'assiette.
    def formula(person, period, parameters):
        params = parameters(
            period
        ).prelevements_sociaux.cotisations_sociales.amo.pensions.secteur_public
        pension = max_(person("pension_retraite_rcar", period), 0.0)
        cotisation = clip(
            params.taux * pension, params.minimum_mensuel, params.plafond_mensuel
        )
        return where(pension > 0, cotisation, 0.0)


class cotisation_amo_pensions(Variable):
    value_type = float
    entity = Person
    definition_period = MONTH
    unit = "currency-MAD"
    label = "Cotisation AMO mensuelle totale prélevée sur les pensions (CNSS et RCAR)"
    reference = (
        "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=6",  # Décret 2-05-734, art. 3
        "https://www.sgg.gov.ma/BO/bo_fr/2005/bo_5344_fr.pdf#page=7",  # Décret 2-05-735, art. 2
    )

    def formula(person, period, parameters):
        return person("cotisation_amo_pension_cnss", period) + person(
            "cotisation_amo_pension_rcar", period
        )
