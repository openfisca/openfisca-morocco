"""Tests unitaires et adversariaux des taxes locales (loi n° 47-06 et textes antérieurs)."""

import numpy as np
import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem


def _build_tbs():
    return CountryTaxBenefitSystem()


def _households_sim(tbs, data):
    return SimulationBuilder().build_from_entities(tbs, data)


def test_parametres_taxe_urbaine_et_taxe_d_habitation():
    tbs = _build_tbs()
    p_2007 = tbs.parameters("2007-01-01").fiscalite_locale.taxe_habitation
    assert p_2007.abattement_residence_principale == 0.75
    assert p_2007.reduction_ex_province_tanger == 0.5
    assert p_2007.duree_exoneration_construction_neuve == 5
    assert p_2007.franchise == 10.0
    seuils = list(p_2007.bareme_taxe_urbaine.thresholds)
    taux = list(p_2007.bareme_taxe_urbaine.rates)
    assert seuils == [0.0, 3000.0, 6000.0, 12000.0, 24000.0, 36000.0, 60000.0]
    assert taux == [0.0, 0.10, 0.16, 0.20, 0.24, 0.28, 0.30]

    p_2008 = tbs.parameters("2008-01-01").fiscalite_locale.taxe_habitation
    assert p_2008.franchise == 100.0
    assert list(p_2008.bareme.thresholds) == [
        0.0,
        5000.0,
        20000.0,
        40000.0,
    ]

    p_2021 = tbs.parameters("2021-01-01").fiscalite_locale.taxe_habitation
    assert p_2021.franchise == 200.0


def test_parametres_taxe_d_edilite_et_de_services_communaux():
    tbs = _build_tbs()
    p_2007 = tbs.parameters("2007-01-01").fiscalite_locale.taxe_services_communaux
    assert p_2007.taux_urbain == 0.10
    assert p_2007.taux_peripherie == 0.06
    p_2008 = tbs.parameters("2008-01-01").fiscalite_locale.taxe_services_communaux
    assert p_2008.taux_urbain == 0.105
    assert p_2008.taux_peripherie == 0.065


def test_parametres_debits_boissons_et_taxe_de_sejour_avant_2008():
    tbs = _build_tbs()
    p_boissons_2007 = tbs.parameters("2007-01-01").fiscalite_locale.taxe_debits_boissons
    assert p_boissons_2007.taux_minimum == 0.0
    assert p_boissons_2007.taux_maximum == 0.10
    p_boissons_2008 = tbs.parameters("2008-01-01").fiscalite_locale.taxe_debits_boissons
    assert p_boissons_2008.taux_minimum == 0.02
    assert p_boissons_2008.taux_maximum == 0.10

    p_sejour = tbs.parameters("2007-01-01").fiscalite_locale.taxe_sejour.tarif_communal
    attendus = {
        "luxe": (0.0, 30.0),
        "hotel_5_etoiles": (0.0, 25.0),
        "hotel_4_etoiles": (0.0, 7.0),
        "hotel_3_etoiles": (0.0, 5.0),
        "hotel_1_2_etoiles": (0.0, 3.0),
    }
    for categorie, (minimum, maximum) in attendus.items():
        noeud = getattr(p_sejour, categorie)
        assert noeud.minimum == minimum
        assert noeud.maximum == maximum

    p_sejour_2008 = tbs.parameters(
        "2008-01-01"
    ).fiscalite_locale.taxe_sejour.tarif_communal
    assert p_sejour_2008.luxe.minimum == 15.0
    assert p_sejour_2008.hotel_5_etoiles.minimum == 10.0
    assert p_sejour_2008.hotel_4_etoiles.minimum == 5.0
    assert p_sejour_2008.hotel_3_etoiles.minimum == 3.0
    assert p_sejour_2008.hotel_1_2_etoiles.minimum == 2.0


def test_parametres_tub_et_patente():
    tbs = _build_tbs()
    p_tub_2007 = tbs.parameters(
        "2007-01-01"
    ).fiscalite_locale.taxe_terrains_urbains_non_batis
    assert p_tub_2007.franchise == 200.0
    assert p_tub_2007.tarif_communal.zone_immeuble.minimum == 0.0
    assert p_tub_2007.tarif_communal.zone_immeuble.maximum == 4.0
    assert p_tub_2007.tarif_communal.zone_villa_et_autres.minimum == 0.0
    assert p_tub_2007.tarif_communal.zone_villa_et_autres.maximum == 2.0
    p_tub_2008 = tbs.parameters(
        "2008-01-01"
    ).fiscalite_locale.taxe_terrains_urbains_non_batis
    assert p_tub_2008.franchise == 100.0
    p_tub_2021 = tbs.parameters(
        "2021-01-01"
    ).fiscalite_locale.taxe_terrains_urbains_non_batis
    assert p_tub_2021.franchise == 200.0

    p_patente = tbs.parameters("2007-01-01").fiscalite_locale.patente
    assert p_patente.taux.tableau_a_hors_classe == 0.30
    assert p_patente.taux.tableau_a_1re_classe == 0.25
    assert p_patente.taux.tableau_a_2e_3e_4e_classe == 0.15
    assert p_patente.taux.tableau_a_5e_6e_classe == 0.10
    assert p_patente.taux.tableau_a_7e_classe == 0.05
    assert p_patente.taux.tableau_b_1re_classe == 0.20
    assert p_patente.taux.tableau_b_2e_classe == 0.10
    assert p_patente.seuil_non_recouvrement == 10.0
    # Droit minimum de la 5e classe du tableau A (article 9, BO n° 2751).
    minima_5e = p_patente.droit_minimum.tableau_a_5e_classe
    assert minima_5e.commune_urbaine_plus_150k == 60.0
    assert minima_5e.commune_urbaine_50k_150k == 50.0
    assert minima_5e.commune_urbaine_20k_50k == 40.0
    assert minima_5e.commune_urbaine_moins_20k == 35.0
    assert minima_5e.commune_rurale == 25.0


def test_gardes_avant_debut_de_modelisation():
    tbs = _build_tbs()
    data = {
        "persons": {"p": {}, "g": {}},
        "households": {
            "menage": {
                "adults": ["p"],
                "valeur_locative_logement": {"1989": 36000.0},
                "habitation_principale": {"1989": True},
                "annees_depuis_achevement_construction": {"1989": 2},
                "superficie_terrain_urbain_non_bati": {"1989": 100.0},
                "zone_tub": {"1989": "zone_immeuble"},
                "taux_communal_tub": {"1989": 4.0},
            }
        },
        "companies": {
            "entreprise": {
                "membres": ["g"],
                "valeur_locative_professionnelle": {"1975": 100000.0},
                "classe_patente": {"1975": "tableau_a_hors_classe"},
                "categorie_commune_patente": {"1975": "commune_urbaine_plus_150k"},
                "recettes_boissons_hors_tva": {"1989": 100000.0},
                "taux_communal_debits_boissons": {"1989": 0.05},
                "categorie_etablissement_sejour": {"1989": "luxe"},
                "nuitees_totales": {"1989": 100},
                "taux_communal_sejour": {"1989": 20.0},
            }
        },
    }
    sim = SimulationBuilder().build_from_entities(tbs, data)
    assert sim.calculate("taxe_habitation", "1989")[0] == 0.0
    assert sim.calculate("taxe_services_communaux", "1989")[0] == 0.0
    assert sim.calculate("taxe_terrains_urbains_non_batis", "1989")[0] == 0.0
    assert sim.calculate("taux_tub_legal_minimum", "1989")[0] == 0.0
    assert sim.calculate("taux_tub_legal_maximum", "1989")[0] == 0.0
    assert not sim.calculate("taux_communal_tub_dans_intervalle_legal", "1989")[0]
    assert sim.calculate("taxe_professionnelle", "1975")[0] == 0.0
    assert sim.calculate("taxe_debits_boissons", "1989")[0] == 0.0
    # La taxe de séjour n'est en vigueur qu'en cours d'année 1990 : l'exercice
    # annuel 1990 renvoie zéro (premier exercice modélisé : 1991).
    assert sim.calculate("taxe_sejour", "1990")[0] == 0.0


def test_taxe_habitation_2007_adversariale():
    tbs = _build_tbs()
    data = {
        "persons": {f"p{i}": {} for i in range(4)},
        "households": {
            "negative": {
                "adults": ["p0"],
                "valeur_locative_logement": {"2007": -36000.0},
                "annees_depuis_achevement_construction": {"2007": 0},
            },
            "tanger_principale": {
                "adults": ["p1"],
                "valeur_locative_logement": {"2007": 36000.0},
                "habitation_principale": {"2007": True},
                "immeuble_ex_province_tanger": {"2007": True},
                "annees_depuis_achevement_construction": {"2007": 0},
            },
            "construction_5_ans": {
                "adults": ["p2"],
                "valeur_locative_logement": {"2007": 36000.0},
                "annees_depuis_achevement_construction": {"2007": 5},
            },
            "construction_6_ans": {
                "adults": ["p3"],
                "valeur_locative_logement": {"2007": 36000.0},
                "annees_depuis_achevement_construction": {"2007": 6},
            },
        },
    }
    sim = _households_sim(tbs, data)
    np.testing.assert_allclose(
        sim.calculate("taxe_habitation", "2007"),
        [0.0, 390.0, 0.0, 6540.0],
    )


def test_taxe_services_communaux_2007_adversariale():
    tbs = _build_tbs()
    data = {
        "persons": {f"p{i}": {} for i in range(3)},
        "households": {
            "negative": {
                "adults": ["p0"],
                "valeur_locative_logement": {"2007": -36000.0},
                "annees_depuis_achevement_construction": {"2007": 2},
            },
            "periode": {
                "adults": ["p1"],
                "valeur_locative_logement": {"2007": 36000.0},
                "bien_situe_zone_peripherique": {"2007": True},
                "annees_depuis_achevement_construction": {"2007": 1},
            },
            "hors_periode": {
                "adults": ["p2"],
                "valeur_locative_logement": {"2007": 36000.0},
                "annees_depuis_achevement_construction": {"2007": 0},
            },
        },
    }
    sim = _households_sim(tbs, data)
    np.testing.assert_allclose(
        sim.calculate("taxe_services_communaux", "2007"),
        [0.0, 2160.0, 0.0],
    )


def test_patente_adversariale_et_grand_effectif():
    tbs = _build_tbs()
    donnees = {
        "classe_a_hc": {
            "valeur_locative_professionnelle": 100000.0,
            "classe_patente": "tableau_a_hors_classe",
            "categorie_commune_patente": "commune_urbaine_plus_150k",
        },
        "minimum_5e_rural": {
            "valeur_locative_professionnelle": 100.0,
            "classe_patente": "tableau_a_5e_classe",
            "categorie_commune_patente": "commune_rurale",
        },
        "cinquieme_sans_categorie": {
            "valeur_locative_professionnelle": 100.0,
            "classe_patente": "tableau_a_5e_classe",
        },
        "sixieme_sans_plancher": {
            "valeur_locative_professionnelle": 500.0,
            "classe_patente": "tableau_a_6e_classe",
        },
        "septieme_exoneree": {
            "valeur_locative_professionnelle": 10000.0,
            "classe_patente": "tableau_a_7e_classe",
            "patente_personne_physique_7e_classe": True,
        },
        "septieme_imposable": {
            "valeur_locative_professionnelle": 10000.0,
            "classe_patente": "tableau_a_7e_classe",
        },
        "non_renseignee": {
            "valeur_locative_professionnelle": 100000.0,
        },
        "negative": {
            "valeur_locative_professionnelle": -100000.0,
            "classe_patente": "tableau_a_hors_classe",
            "categorie_commune_patente": "commune_urbaine_plus_150k",
        },
        "sous_seuil": {
            "valeur_locative_professionnelle": 50.0,
            "classe_patente": "tableau_a_6e_classe",
        },
        "tableau_b_2e": {
            "valeur_locative_professionnelle": 1000.0,
            "classe_patente": "tableau_b_2e_classe",
        },
    }
    societes = {
        nom: {
            **({"membres": ["gerant"]} if nom == "classe_a_hc" else {}),
            "valeur_locative_professionnelle": {
                "2007": valeurs["valeur_locative_professionnelle"]
            },
            **(
                {"classe_patente": {"2007": valeurs["classe_patente"]}}
                if "classe_patente" in valeurs
                else {}
            ),
            **(
                {
                    "categorie_commune_patente": {
                        "2007": valeurs["categorie_commune_patente"]
                    }
                }
                if "categorie_commune_patente" in valeurs
                else {}
            ),
            **(
                {
                    "patente_personne_physique_7e_classe": {
                        "2007": valeurs["patente_personne_physique_7e_classe"]
                    }
                }
                if "patente_personne_physique_7e_classe" in valeurs
                else {}
            ),
        }
        for nom, valeurs in donnees.items()
    }

    noms = list(donnees)
    sim = SimulationBuilder().build_from_entities(
        tbs,
        {
            "persons": {"gerant": {}},
            "companies": societes,
        },
    )
    resultat = sim.calculate("taxe_professionnelle", "2007")
    attendu = {
        "classe_a_hc": 30000.0,
        "minimum_5e_rural": 25.0,
        "cinquieme_sans_categorie": 10.0,
        "sixieme_sans_plancher": 50.0,
        "septieme_exoneree": 0.0,
        "septieme_imposable": 500.0,
        "non_renseignee": 0.0,
        # Valeur locative négative ramenée à zéro, puis droit minimum de la
        # hors classe en commune urbaine de plus de 150 000 habitants.
        "negative": 750.0,
        "sous_seuil": 0.0,
        "tableau_b_2e": 100.0,
    }
    for nom, valeur in attendu.items():
        indice = noms.index(nom)
        assert resultat[indice] == pytest.approx(valeur), nom

    # Grand effectif vectorisé.
    n = 500
    societes = {
        f"ent_{i}": {
            "valeur_locative_professionnelle": {"2007": 10000.0},
            "classe_patente": {"2007": "tableau_b_1re_classe"},
        }
        for i in range(n)
    }
    societes["ent_0"]["membres"] = ["gerant"]
    sim = SimulationBuilder().build_from_entities(
        tbs, {"persons": {"gerant": {}}, "companies": societes}
    )
    resultat = sim.calculate("taxe_professionnelle", "2007")
    assert resultat.shape == (n,)
    assert np.allclose(resultat, 2000.0)


def test_tub_adversariale_et_frontiere_2007_2008():
    tbs = _build_tbs()
    for year, attendu in [
        ("2007", [401.0, 0.0, 0.0, 200.5]),
        ("2008", [404.0, 100.0, 0.0, 202.0]),
    ]:
        data = {
            "persons": {f"p{i}": {} for i in range(4)},
            "households": {
                "fraction": {
                    "adults": ["p0"],
                    "superficie_terrain_urbain_non_bati": {year: 100.25},
                    "zone_tub": {year: "zone_immeuble"},
                    "taux_communal_tub": {year: 4.0},
                },
                "franchise": {
                    "adults": ["p1"],
                    "superficie_terrain_urbain_non_bati": {year: 25.0},
                    "zone_tub": {year: "zone_immeuble"},
                    "taux_communal_tub": {year: 4.0},
                },
                "negative": {
                    "adults": ["p2"],
                    "superficie_terrain_urbain_non_bati": {year: -10.0},
                    "zone_tub": {year: "zone_immeuble"},
                    "taux_communal_tub": {year: 4.0},
                },
                "villa": {
                    "adults": ["p3"],
                    "superficie_terrain_urbain_non_bati": {year: 100.25},
                    "zone_tub": {year: "zone_villa_et_autres"},
                    "taux_communal_tub": {year: 2.0},
                },
            },
        }
        sim = _households_sim(tbs, data)
        np.testing.assert_allclose(
            sim.calculate("taxe_terrains_urbains_non_batis", year),
            attendu,
            atol=0.01,
        )


def test_debits_boissons_et_sejour_adversariaux():
    tbs = _build_tbs()
    data = {
        "persons": {"gerant": {}},
        "companies": {
            "debts_2007": {
                "membres": ["gerant"],
                "recettes_boissons_hors_tva": {"2007": -1000.0},
                "taux_communal_debits_boissons": {"2007": 0.05},
            },
            "sejour_2007": {
                "categorie_etablissement_sejour": {"2007": "hotel_3_etoiles"},
                "nuitees_totales": {"2007": 100},
                "nuitees_enfants_moins_10_ans": {"2007": 150},
                "taux_communal_sejour": {"2007": 10.0},
            },
            "sejour_4_etoiles_2007": {
                "categorie_etablissement_sejour": {"2007": "hotel_4_etoiles"},
                "nuitees_totales": {"2007": 100},
                "taux_communal_sejour": {"2007": 100.0},
                "prix_nuitee_par_personne": {"2007": 100.0},
            },
            "sejour_motel_2008": {
                "categorie_etablissement_sejour": {"2008": "motel"},
                "nuitees_totales": {"2008": 100},
                "taux_communal_sejour": {"2008": 1.0},
            },
        },
    }
    sim = SimulationBuilder().build_from_entities(tbs, data)
    assert sim.calculate("taxe_debits_boissons", "2007")[0] == 0.0
    assert sim.calculate("taxe_sejour", "2007")[0] == 0.0
    # Le plafond de 10 % du prix de la nuitée ne vise que luxe et 5 étoiles :
    # un hôtel 4 étoiles reste plafonné au maximum de 7 DH.
    assert sim.calculate("taxe_sejour", "2007")[2] == 700.0
    assert sim.calculate("taxe_sejour", "2008")[3] == 200.0
