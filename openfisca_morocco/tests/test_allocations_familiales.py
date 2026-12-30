"""Unit tests for CNSS Family Allowances (Allocations familiales).

Tests the statutory rules encoded from:
- Dahir portant loi n° 1-72-184 du 27 juillet 1972 (articles 40 et 41)
- Décret n° 2-72-541, article 6 (âges limites)
- Décret n° 2-63-426 du 11 novembre 1963 (16 DH par enfant et condition de
  salaire de 80 DH), décret royal n° 1007-65 du 31 décembre 1965 (24 DH au
  1er janvier 1966), Décrets n° 2-78-622, 2-79-691 modifié (dont 2-87-745,
  2-91-51, 2-94-529, 2-96-808 et 2-01-2722) : paramètres historisés depuis
  1963, calcul des allocations depuis 1979
- Décret n° 2-08-358, modifié par les décrets n° 2-19-750 et n° 2-23-715
  (condition de salaire de l'article 2 et montants)
- Dispenses de la condition de salaire : décret n° 2-72-541 art. 8 (rédaction
  du décret n° 2-82-667, pensionnés de vieillesse ou d'invalidité depuis le
  1er avril 1983) et loi n° 03-14 art. 40 (bénéficiaires de l'IPE depuis le
  1er décembre 2014)
- Historical statutory schedules as a cross-check; the
  amounts follow Décrets 2-63-426, 1007-65, 2-78-622, 2-87-745, 2-91-51,
  2-94-529, 2-96-808, 2-08-358, 2-19-750 and 2-23-715, and the ages follow
  Décret 2-72-541 art. 6.
"""

import pytest
from openfisca_core.errors.parameter_not_found_error import ParameterNotFoundError
from openfisca_core.simulation_builder import SimulationBuilder

import openfisca_morocco

CHILD = {"birth": {"ETERNITY": "2015-01-01"}}


@pytest.fixture
def tbs():
    return openfisca_morocco.CountryTaxBenefitSystem()


def test_family_allowance_grid_parameters(tbs):
    params = tbs.parameters(
        "2025-01"
    ).prestations.contributives.allocations_familiales.cnss
    assert params.plafond_enfants == 6
    assert params.montant_enfants_1_a_3 == 300.0
    assert params.montant_enfants_4_a_6 == 100.0
    assert params.part_smig_minimale == 0.6


def test_family_allowances_progression(tbs):
    expected_scale = {
        0: 0.0,
        1: 300.0,
        2: 600.0,
        3: 900.0,
        4: 1000.0,
        5: 1100.0,
        6: 1200.0,
        7: 1200.0,
        10: 1200.0,
    }

    sb = SimulationBuilder()
    households_def = {}
    persons_def = {}

    for count in expected_scale:
        h_id = f"famille_{count}"
        adult_id = f"adult_{count}"
        persons_def[adult_id] = {"salaire_brut": {"2025-01": 3000}}
        child_ids = [f"child_{count}_{i}" for i in range(count)]
        for cid in child_ids:
            persons_def[cid] = dict(CHILD)
        households_def[h_id] = {
            "adults": [adult_id],
            "children": child_ids,
        }

    sim = sb.build_from_entities(
        tbs,
        {
            "households": households_def,
            "persons": persons_def,
        },
    )

    hh = sim.household
    actual_amounts = hh("allocations_familiales", "2025-01")
    actual_counts = hh("nombre_enfants", "2025-01")

    for idx, count in enumerate(expected_scale.keys()):
        assert actual_counts[idx] == count
        assert actual_amounts[idx] == pytest.approx(expected_scale[count], abs=1e-5)


def test_family_allowances_direct_input_override(tbs):
    sb = SimulationBuilder()
    sim = sb.build_from_dict(
        tbs,
        {
            "persons": {"p1": {"salaire_brut": {"2025-01": 3000}}},
            "households": {
                "f1": {"adults": ["p1"], "nombre_enfants": {"2025-01": 5}},
            },
        },
    )
    hh = sim.household
    assert hh("nombre_enfants", "2025-01")[0] == 5
    assert hh("allocations_familiales", "2025-01")[0] == pytest.approx(1100.0, abs=1e-5)


def test_family_allowances_flat_rate_above_smig_threshold(tbs):
    """Statutory check: above the 60 % SMIG/SMAG floor, the allowance is flat rate per child.

    The employer pays 6.40% contribution on gross salary, while the employee receives
    the statutory allowance regardless of whether their gross salary is just above
    the 60 % SMIG/SMAG threshold (3,000 DH), at the CNSS ceiling (6,000 DH), or high
    above the ceiling (50,000 DH).
    """
    sb = SimulationBuilder()
    sim = sb.build_from_dict(
        tbs,
        {
            "persons": {
                "low": {"salaire_brut": {"2025-01": 3000}},
                "mid": {"salaire_brut": {"2025-01": 6000}},
                "high": {"salaire_brut": {"2025-01": 50000}},
                "c1": dict(CHILD),
                "c2": dict(CHILD),
                "c3": dict(CHILD),
            },
            "households": {
                "h_low": {"adults": ["low"], "children": ["c1"]},
                "h_mid": {"adults": ["mid"], "children": ["c2"]},
                "h_high": {"adults": ["high"], "children": ["c3"]},
            },
        },
    )
    hh = sim.household
    af = hh("allocations_familiales", "2025-01")
    assert af[0] == 300.0
    assert af[1] == 300.0
    assert af[2] == 300.0


def _benefit(tbs, child, period="2025-01"):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {
                    "birth": {"ETERNITY": "1980-01-01"},
                    "salaire_brut": {period: 3000},
                },
                "child": child,
            },
            "households": {
                "family": {"adults": ["adult"], "children": ["child"]},
            },
        },
    )
    return float(simulation.calculate("allocations_familiales", period)[0])


def test_age_boundaries_and_schooling_branches(tbs):
    assert _benefit(tbs, {"birth": {"ETERNITY": "2013-06-01"}}) == 300  # 11
    assert _benefit(tbs, {"birth": {"ETERNITY": "2013-01-01"}}) == 0  # 12, no flag
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2013-01-01"},
                "enfant_scolarise_cnss": {"2025-01": True},
            },
        )
        == 300
    )
    assert _benefit(tbs, {"birth": {"ETERNITY": "2007-06-01"}}) == 0  # 17, no flag
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2007-06-01"},
                "enfant_apprenti_cnss": {"2025-01": True},
            },
        )
        == 300
    )
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2007-01-01"},
                "enfant_apprenti_cnss": {"2025-01": True},
            },
        )
        == 0
    )  # 18, apprenticeship ends before 18
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2007-01-01"},
                "enfant_scolarise_cnss": {"2025-01": True},
            },
        )
        == 300
    )  # 18, studies continue to 21
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2005-01-01"},
                "enfant_etudes_superieures_cnss": {"2025-01": True},
            },
        )
        == 300
    )  # 20
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2005-01-01"},
                "enfant_scolarise_cnss": {"2025-01": True},
            },
        )
        == 300
    )  # 20, scolarisé
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2004-01-01"},
                "enfant_scolarise_cnss": {"2025-01": True},
            },
        )
        == 0
    )  # 21, scolarisé, excluded
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2007-01-01"},
                "enfant_etudes_superieures_cnss": {"2025-01": True},
            },
        )
        == 300
    )  # 18, higher studies start at 18
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2008-01-01"},
                "enfant_etudes_superieures_cnss": {"2025-01": True},
            },
        )
        == 300
    )  # 17, studies (including higher) up to 21
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2004-01-01"},
                "enfant_etudes_superieures_cnss": {"2025-01": True},
            },
        )
        == 0
    )  # 21, higher studies end before 21


def test_higher_study_flag_is_a_study_variant_from_12(tbs):
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2013-01-01"},
                "enfant_etudes_superieures_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_child_born_during_the_month_is_entitled_for_that_month(tbs):
    assert _benefit(tbs, {"birth": {"ETERNITY": "2025-01-15"}}) == 300
    assert _benefit(tbs, {"birth": {"ETERNITY": "2025-02-01"}}) == 0


def test_future_birth_is_not_eligible(tbs):
    assert _benefit(tbs, {"birth": {"ETERNITY": "2030-01-01"}}) == 0


def test_missing_birth_is_excluded_from_age_bands_but_not_from_disability(tbs):
    assert _benefit(tbs, {}) == 0
    assert (
        _benefit(
            tbs,
            {
                "enfant_handicape_cnss": {"2025-01": True},
                "enfant_handicape_sans_revenu_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_leap_day_birth_follows_the_month_start_convention(tbs):
    child = {
        "birth": {"ETERNITY": "2004-02-29"},
        "enfant_scolarise_cnss": {
            "2025-01": True,
            "2025-02": True,
            "2025-03": True,
        },
    }
    assert _benefit(tbs, child, "2025-01") == 300  # still 20
    assert _benefit(tbs, child, "2025-02") == 300  # still 20 on 1 February
    assert _benefit(tbs, child, "2025-03") == 0  # 21 after the anniversary


def test_disabled_child_without_age_limit_only_without_income(tbs):
    base = {"birth": {"ETERNITY": "1990-01-01"}}
    assert (
        _benefit(
            tbs,
            {**base, "enfant_handicape_sans_revenu_cnss": {"2025-01": True}},
        )
        == 0
    )
    assert _benefit(tbs, {**base, "enfant_handicape_cnss": {"2025-01": True}}) == 0
    assert (
        _benefit(
            tbs,
            {
                **base,
                "enfant_handicape_cnss": {"2025-01": True},
                "enfant_handicape_sans_revenu_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_child_over_21_without_disability_not_eligible(tbs):
    assert _benefit(tbs, {"birth": {"ETERNITY": "2002-06-01"}}) == 0


def test_disabled_adult_in_adult_role_is_not_a_child(tbs):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {"birth": {"ETERNITY": "1980-01-01"}},
                "disabled_adult": {
                    "birth": {"ETERNITY": "1990-01-01"},
                    "enfant_handicape_cnss": {"2025-01": True},
                    "enfant_handicape_sans_revenu_cnss": {"2025-01": True},
                },
            },
            "households": {
                "family": {"adults": ["adult", "disabled_adult"]},
            },
        },
    )
    assert float(simulation.calculate("nombre_enfants", "2025-01")[0]) == 0


def test_retroactive_100_dh_from_january_2023(tbs):
    cases = [
        ("2022-12", 4, 936.0),
        ("2023-01", 4, 1000.0),
        ("2022-12", 6, 1008.0),
        ("2023-01", 6, 1200.0),
    ]
    for period, count, expected in cases:
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {"adult": {"salaire_brut": {period: 3000}}},
                "households": {
                    "family": {
                        "adults": ["adult"],
                        "nombre_enfants": {period: count},
                    }
                },
            },
        )
        assert float(
            simulation.calculate("allocations_familiales", period)[0]
        ) == pytest.approx(expected)


def test_disabled_child_12_to_17_eligible_without_schooling(tbs):
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2010-01-01"},
                "enfant_handicape_cnss": {"2025-01": True},
                "enfant_handicape_sans_revenu_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_twelve_year_old_apprentice_eligible(tbs):
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2013-01-01"},
                "enfant_apprenti_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_child_born_on_last_day_of_month_eligible(tbs):
    assert _benefit(tbs, {"birth": {"ETERNITY": "2025-01-31"}}) == 300


def test_wage_condition_threshold_and_108_day_input(tbs):
    part = tbs.parameters(
        "2025-01"
    ).prestations.contributives.allocations_familiales.cnss.part_smig_minimale
    smig = tbs.parameters("2025-01").marche_travail.smig.smig_mensuel
    threshold = float(part * smig)

    def allowance(salaire, jours=True):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {
                    "adult": {
                        "salaire_brut": {"2025-01": salaire},
                        "remplit_condition_108_jours_af": {"2025-01": jours},
                    },
                    "child": dict(CHILD),
                },
                "households": {
                    "family": {"adults": ["adult"], "children": ["child"]},
                },
            },
        )
        return float(simulation.calculate("allocations_familiales", "2025-01")[0])

    assert allowance(threshold) == 300.0
    assert allowance(threshold - 0.01) == 0.0
    assert allowance(threshold, jours=False) == 0.0


@pytest.mark.parametrize(
    ("period", "rangs_1_a_3", "rangs_4_a_6"),
    [
        ("1963-12", 16, 16),  # décret 2-63-426, art. 1, BO 2666 p. 1849
        ("1965-12", 16, 16),
        ("1966-01", 24, 24),  # décret royal 1007-65, BO 2778 p. 112
        ("1978-12", 24, 24),
        ("1979-01", 36, 36),  # décret 2-78-622, BO 3469 p. 258
        ("1987-12", 36, 36),
        ("1988-01", 54, 36),  # décret 2-87-745, BO 3923 p. 47
        ("1991-01", 80, 36),  # décret 2-91-51, BO 4088 p. 105
        ("1994-06", 80, 36),
        ("1994-07", 100, 36),  # décret 2-94-529, BO 4268 p. 401-402
        ("1996-07", 150, 36),  # décret 2-96-808, BO 4436 p. 785-786
        ("2008-06", 150, 36),
        ("2008-07", 200, 36),  # décret 2-08-358, BO 5649 p. 2235
    ],
)
def test_family_allowance_amounts_history(tbs, period, rangs_1_a_3, rangs_4_a_6):
    params = tbs.parameters(
        period
    ).prestations.contributives.allocations_familiales.cnss
    assert params.montant_enfants_1_a_3 == rangs_1_a_3
    assert params.montant_enfants_4_a_6 == rangs_4_a_6


def test_agricultural_wage_condition_uses_60_percent_smag(tbs):
    """Décret n° 2-08-358 art. 2: agricultural workers use 60 % of monthly SMAG."""
    # April 2026: SMAG = 97.44 * 26 = 2,533.44 -> 60% = 1,520.064 DH
    # (vs non-agricultural SMIG = 3,422.72 -> 60% = 2,053.632 DH).
    smag_threshold_apr = float(
        0.6 * tbs.parameters("2026-04").marche_travail.smag.smag_mensuel
    )
    # March 2026 still uses April 2025 SMAG (93.00 * 26 = 2,418.00 -> 60% = 1,450.80 DH).
    smag_threshold_mar = float(
        0.6 * tbs.parameters("2026-03").marche_travail.smag.smag_mensuel
    )
    assert smag_threshold_mar == pytest.approx(1450.80, abs=0.01)
    assert smag_threshold_apr == pytest.approx(1520.064, abs=0.01)

    sim = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "agri_ok": {
                    "salaire_brut": {"2026-04": 1600.0},
                    "secteur_agricole": {"2026-04": True},
                },
                "agri_low": {
                    "salaire_brut": {"2026-04": 1500.0},
                    "secteur_agricole": {"2026-04": True},
                },
                "non_agri_same_wage": {
                    "salaire_brut": {"2026-04": 1600.0},
                    "secteur_agricole": {"2026-04": False},
                },
                "c1": dict(CHILD),
                "c2": dict(CHILD),
                "c3": dict(CHILD),
            },
            "households": {
                "h_agri_ok": {"adults": ["agri_ok"], "children": ["c1"]},
                "h_agri_low": {"adults": ["agri_low"], "children": ["c2"]},
                "h_non_agri": {"adults": ["non_agri_same_wage"], "children": ["c3"]},
            },
        },
    )
    assert list(sim.calculate("allocations_familiales", "2026-04")) == pytest.approx(
        [300.0, 0.0, 0.0]
    )

    # March 2026 boundary: 1,500 DH passes 60% SMAG in March (1,450.80) but fails in April (1,520.06).
    sim_mar = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "agri": {
                    "salaire_brut": {"2026-03": 1500.0, "2026-04": 1500.0},
                    "secteur_agricole": {"2026-03": True, "2026-04": True},
                },
                "c": dict(CHILD),
            },
            "households": {"h": {"adults": ["agri"], "children": ["c"]}},
        },
    )
    assert float(sim_mar.calculate("allocations_familiales", "2026-03")[0]) == 300.0
    assert float(sim_mar.calculate("allocations_familiales", "2026-04")[0]) == 0.0


@pytest.mark.parametrize(
    ("period", "seuil"),
    [
        ("1979-01", 80.0),  # décret 2-78-622, art. 2, BO 3469 p. 258
        ("2002-02", 80.0),
        ("2002-04", 500.0),  # décret 2-01-2722, BO 4988 p. 159 (21 mars 2002)
        ("2008-06", 500.0),
    ],
)
def test_family_allowance_fixed_wage_condition_before_2008(tbs, period, seuil):
    """Avant 2008-07 : salaire minimum fixe ; allocation simulable depuis 1979."""
    from openfisca_core.simulation_builder import SimulationBuilder

    def allowance(salaire):
        simulation = SimulationBuilder().build_from_entities(
            tbs,
            {
                "persons": {
                    "adult": {"salaire_brut": {period: salaire}},
                    "child": {"birth": {"ETERNITY": f"{int(period[:4]) - 3}-01-01"}},
                },
                "households": {"family": {"adults": ["adult"], "children": ["child"]}},
            },
        )
        return float(simulation.calculate("allocations_familiales", period)[0])

    montant = float(
        tbs.parameters(
            period
        ).prestations.contributives.allocations_familiales.cnss.montant_enfants_1_a_3
    )
    assert allowance(seuil) == montant
    assert allowance(seuil - 0.01) == 0.0


def _condition_salaire(tbs, period, **inputs):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {name: {period: value} for name, value in inputs.items()}
            },
            "households": {"h": {"adults": ["adult"]}},
        },
    )
    return bool(simulation.calculate("remplit_condition_salaire_af", period)[0])


def _nombre_enfants(tbs, period, child_inputs, child_birth="1970-01-01"):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {"salaire_brut": {period: 3000}},
                "child": {
                    "birth": {"ETERNITY": child_birth},
                    **child_inputs,
                },
            },
            "households": {"family": {"adults": ["adult"], "children": ["child"]}},
        },
    )
    return int(simulation.calculate("nombre_enfants", period)[0])


def test_residence_condition_on_adult_and_child(tbs):
    def allowance(adult_reside, child_reside):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {
                    "adult": {
                        "salaire_brut": {"2025-01": 3000},
                        "reside_au_maroc": {"2025-01": adult_reside},
                    },
                    "child": {
                        "birth": {"ETERNITY": "2015-01-01"},
                        "reside_au_maroc": {"2025-01": child_reside},
                    },
                },
                "households": {"family": {"adults": ["adult"], "children": ["child"]}},
            },
        )
        return float(simulation.calculate("allocations_familiales", "2025-01")[0])

    assert allowance(True, True) == 300.0
    assert allowance(False, True) == 0.0
    assert allowance(True, False) == 0.0


def test_nonresident_child_excluded_while_resident_sibling_counted(tbs):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {"salaire_brut": {"2025-01": 3000}},
                "nonresident": {
                    "birth": {"ETERNITY": "2015-01-01"},
                    "reside_au_maroc": {"2025-01": False},
                },
                "resident": {"birth": {"ETERNITY": "2015-01-01"}},
            },
            "households": {
                "family": {
                    "adults": ["adult"],
                    "children": ["nonresident", "resident"],
                }
            },
        },
    )
    assert int(simulation.calculate("nombre_enfants", "2025-01")[0]) == 1
    assert float(simulation.calculate("allocations_familiales", "2025-01")[0]) == 300.0


def test_residence_condition_with_multiple_adults(tbs):
    def allowance(second_adult_resident):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {
                    "nonresident": {
                        "salaire_brut": {"2025-01": 3000},
                        "reside_au_maroc": {"2025-01": False},
                    },
                    "resident": {
                        "salaire_brut": {"2025-01": 0},
                        "reside_au_maroc": {"2025-01": second_adult_resident},
                    },
                    "child": {"birth": {"ETERNITY": "2015-01-01"}},
                },
                "households": {
                    "family": {
                        "adults": ["nonresident", "resident"],
                        "children": ["child"],
                    }
                },
            },
        )
        return float(simulation.calculate("allocations_familiales", "2025-01")[0])

    assert allowance(True) == 0.0
    # The second adult has no salary; neither adult satisfies both conditions.
    assert allowance(False) == 0.0


def test_under_12_exclusive_charge_flag_only_affects_under_12_branch(tbs):
    under_12 = {"birth": {"ETERNITY": "2014-01-01"}}
    assert _benefit(tbs, under_12) == 300
    assert (
        _benefit(
            tbs,
            {
                **under_12,
                "enfant_charge_exclusive_effective_cnss": {"2025-01": True},
            },
        )
        == 300
    )
    assert (
        _benefit(
            tbs,
            {
                **under_12,
                "enfant_charge_exclusive_effective_cnss": {"2025-01": False},
            },
        )
        == 0
    )
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2013-01-01"},
                "enfant_scolarise_cnss": {"2025-01": True},
                "enfant_charge_exclusive_effective_cnss": {"2025-01": False},
            },
        )
        == 300
    )


def test_girl_or_sister_branch_default_false_age_limit_and_residence(tbs):
    young_adult = {"birth": {"ETERNITY": "2005-01-01"}}
    assert _benefit(tbs, young_adult) == 0
    assert (
        _benefit(tbs, {**young_adult, "enfant_fille_ou_soeur_cnss": {"2025-01": True}})
        == 300
    )
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2004-01-01"},
                "enfant_fille_ou_soeur_cnss": {"2025-01": True},
            },
        )
        == 0
    )
    assert (
        _benefit(
            tbs,
            {
                **young_adult,
                "enfant_fille_ou_soeur_cnss": {"2025-01": True},
                "reside_au_maroc": {"2025-01": False},
            },
        )
        == 0
    )
    assert (
        _benefit(
            tbs,
            {
                "birth": {"ETERNITY": "2015-01-01"},
                "enfant_charge_exclusive_effective_cnss": {"2025-01": False},
                "enfant_fille_ou_soeur_cnss": {"2025-01": True},
            },
        )
        == 300
    )


def test_disabled_child_age_and_father_resources_chronology(tbs):
    def count(period, birth, pere=True, sans_revenu=True):
        return _nombre_enfants(
            tbs,
            period,
            {
                "enfant_handicape_cnss": {period: True},
                "enfant_handicape_sans_revenu_cnss": {period: sans_revenu},
                "pere_ressources_insuffisantes_handicape_cnss": {period: pere},
            },
            child_birth=birth,
        )

    # 1990: 1972 art. 6(d), under 21 only.
    assert count("1990-01", "1970-01-01") == 1  # 20
    assert count("1990-01", "1965-01-01") == 0  # 25
    # 1994-04 is still the old regime; 1994-05 is the first monthly period
    # after loi 07-92 art. 21 took effect (1994-04-20).
    assert count("1994-04", "1969-01-01", pere=True) == 0  # 25
    assert count("1994-05", "1969-01-01", pere=True) == 1
    assert count("1994-05", "1969-01-01", pere=False) == 0
    assert count("1994-05", "1974-01-01", pere=False) == 1  # 20, under-21 branch
    assert count("1995-12", "1975-01-01", pere=False) == 1  # 20, before 2-96-319
    # 1996-01 rewrite: no age limit, but the father-resources condition applies
    # even to an under-21 disabled child.
    assert count("1996-01", "1969-01-01", pere=True) == 1  # 27
    assert count("1996-01", "1969-01-01", pere=False) == 0
    assert count("1996-01", "1976-01-01", pere=False) == 0  # 20
    assert count("1996-01", "1976-01-01", pere=True) == 1
    # No stable income remains required regardless of the father flag.
    assert count("2025-01", "1990-01-01", pere=True, sans_revenu=False) == 0
    assert count("2025-01", "1990-01-01", pere=False) == 0
    assert count("2025-01", "1990-01-01", pere=True) == 1


def test_108_day_affiliation_default_true_and_multi_adult(tbs):
    def allowance(second_adult_jours):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {
                    "adult_without_wage": {
                        "salaire_brut": {"2025-01": 0},
                        "remplit_condition_108_jours_af": {"2025-01": True},
                    },
                    "adult_with_wage": {
                        "salaire_brut": {"2025-01": 3000},
                        "remplit_condition_108_jours_af": {
                            "2025-01": second_adult_jours
                        },
                    },
                    "child": {"birth": {"ETERNITY": "2015-01-01"}},
                },
                "households": {
                    "family": {
                        "adults": ["adult_without_wage", "adult_with_wage"],
                        "children": ["child"],
                    }
                },
            },
        )
        return float(simulation.calculate("allocations_familiales", "2025-01")[0])

    assert allowance(True) == 300.0
    assert allowance(False) == 0.0
    # Omitting the flag uses its True default.
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "adult": {"salaire_brut": {"2025-01": 3000}},
                "child": {"birth": {"ETERNITY": "2015-01-01"}},
            },
            "households": {"family": {"adults": ["adult"], "children": ["child"]}},
        },
    )
    assert float(simulation.calculate("allocations_familiales", "2025-01")[0]) == 300.0


@pytest.mark.parametrize(
    ("period", "inputs", "expected"),
    [
        # 2002-03: old fixed 80 DH regime; seasonal flag and average ignored.
        (
            "2002-03",
            {
                "salaire_brut": 80.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 0.0,
            },
            True,
        ),
        (
            "2002-03",
            {
                "salaire_brut": 0.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 500.0,
            },
            False,
        ),
        # 2002-04: first monthly period of Décret 2-01-2722 (2002-03-21).
        (
            "2002-04",
            {
                "salaire_brut": 0.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 500.0,
            },
            True,
        ),
        (
            "2002-04",
            {
                "salaire_brut": 0.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 499.99,
            },
            False,
        ),
        (
            "2002-04",
            {
                "salaire_brut": 5000.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 499.99,
            },
            False,
        ),
        (
            "2002-04",
            {
                "salaire_brut": 500.0,
                "travailleur_saisonnier_af": False,
                "salaire_moyen_saisonnier_12_mois_af": 0.0,
            },
            True,
        ),
        (
            "2002-04",
            {
                "salaire_brut": 499.99,
                "travailleur_saisonnier_af": False,
                "salaire_moyen_saisonnier_12_mois_af": 5000.0,
            },
            False,
        ),
        (
            "2002-04",
            {
                "salaire_brut": 5000.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": -50.0,
            },
            False,
        ),
        # 2008-06: the fixed 500 DH threshold and 1/12 average still apply.
        (
            "2008-06",
            {
                "salaire_brut": 0.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 500.0,
            },
            True,
        ),
        (
            "2008-06",
            {
                "salaire_brut": 0.0,
                "travailleur_saisonnier_af": True,
                "salaire_moyen_saisonnier_12_mois_af": 499.99,
            },
            False,
        ),
    ],
)
def test_seasonal_salary_2002_to_2008(tbs, period, inputs, expected):
    assert _condition_salaire(tbs, period, **inputs) is expected


def test_seasonal_salary_2008_thresholds_sector_and_fallback(tbs):
    smig = float(tbs.parameters("2008-07").marche_travail.smig.smig_mensuel)
    smag = float(tbs.parameters("2008-07").marche_travail.smag.smag_mensuel)
    seuil_smig = 0.6 * smig
    seuil_smag = 0.6 * smag
    assert seuil_smag < seuil_smig

    cases = [
        (0.0, True, seuil_smig, False, True),
        (0.0, True, seuil_smig - 0.01, False, False),
        (0.0, True, seuil_smag, True, True),
        (0.0, True, seuil_smag - 0.01, True, False),
        # Seasonal worker: current high salary cannot rescue a low average.
        (10000.0, True, 0.0, False, False),
        # Non-seasonal worker: average is ignored.
        (0.0, False, 10000.0, False, False),
        (seuil_smig, False, 0.0, False, True),
        # Negative average is clipped and fails.
        (10000.0, True, -100.0, False, False),
    ]
    for salaire, saisonnier, moyenne6, agricole, expected in cases:
        assert (
            _condition_salaire(
                tbs,
                "2008-07",
                salaire_brut=salaire,
                travailleur_saisonnier_af=saisonnier,
                salaire_moyen_saisonnier_6_mois_af=moyenne6,
                secteur_agricole=agricole,
            )
            is expected
        )

    # From 2008-07 the older 1/12 average is ignored.
    assert (
        _condition_salaire(
            tbs,
            "2008-07",
            salaire_brut=0.0,
            travailleur_saisonnier_af=True,
            salaire_moyen_saisonnier_6_mois_af=0.0,
            salaire_moyen_saisonnier_12_mois_af=10000.0,
        )
        is False
    )


@pytest.mark.parametrize("period", ["1983-04", "2002-04", "2008-07"])
def test_pension_waiver_survives_salary_formula_dates(tbs, period):
    year = period[:4]
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "parent": {
                    "birth": {"ETERNITY": "1920-01-01"},
                    "salaire_brut": {period: 0},
                    "travailleur_saisonnier_af": {period: True},
                    "salaire_moyen_saisonnier_6_mois_af": {period: 0},
                    "salaire_moyen_saisonnier_12_mois_af": {period: 0},
                    "duree_assurance_retraite": {year: 5400},
                    "salaire_moyen_reference_retraite": {period: 2000},
                }
            },
            "households": {"h": {"adults": ["parent"]}},
        },
    )
    assert bool(simulation.calculate("remplit_condition_salaire_af", period)[0]) is True


def test_ipe_waiver_survives_low_seasonal_average(tbs):
    simulation = SimulationBuilder().build_from_dict(
        tbs,
        {
            "persons": {
                "parent": {
                    "salaire_brut": {"2014-12": 0},
                    "travailleur_saisonnier_af": {"2014-12": True},
                    "salaire_moyen_saisonnier_6_mois_af": {"2014-12": 0},
                    "salaire_moyen_saisonnier_12_mois_af": {"2014-12": 0},
                    "salaire_moyen_ipe_36_mois": {"2014-12": 4000},
                    "jours_assurance_ipe_36_mois": {"2014-12": 780},
                    "jours_assurance_ipe_12_mois": {"2014-12": 260},
                    "perte_emploi_involontaire": {"2014-12": True},
                    "inscrit_anapec": {"2014-12": True},
                    "date_perte_emploi": {"ETERNITY": "2014-12-10"},
                },
                "child": {"birth": {"ETERNITY": "2010-01-01"}},
            },
            "households": {"family": {"adults": ["parent"], "children": ["child"]}},
        },
    )
    assert (
        bool(simulation.calculate("remplit_condition_salaire_af", "2014-12")[0]) is True
    )
    assert float(simulation.calculate("allocations_familiales", "2014-12")[0]) == 200.0


def test_1961_reserve_older_undeclared_cap_and_pre1979_are_documented_limitations(
    tbs,
):
    # 1961 grandfathering clause not modelled: 79 DH fails, 80 DH qualifies in 1979.
    def allowance_1979(salaire):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {
                    "adult": {"salaire_brut": {"1979-01": salaire}},
                    "child": {"birth": {"ETERNITY": "1975-01-01"}},
                },
                "households": {"family": {"adults": ["adult"], "children": ["child"]}},
            },
        )
        return float(simulation.calculate("allocations_familiales", "1979-01")[0])

    assert allowance_1979(79.0) == 0.0
    assert allowance_1979(80.0) == 36.0

    # The older six-declared + four-undeclared ceiling is not modelled: a single
    # six-child cap applies throughout the modelled range.
    expected = {"1979-01": 216.0, "1980-01": 216.0, "2003-01": 558.0}
    for period, expected_amount in expected.items():
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {"adult": {"salaire_brut": {period: 3000}}},
                "households": {
                    "family": {
                        "adults": ["adult"],
                        "nombre_enfants": {period: 7},
                    }
                },
            },
        )
        assert (
            float(simulation.calculate("allocations_familiales", period)[0])
            == expected_amount
        )

    with pytest.raises(ParameterNotFoundError):
        simulation = SimulationBuilder().build_from_dict(
            tbs,
            {
                "persons": {"adult": {"salaire_brut": {"1978-12": 3000}}},
                "households": {
                    "family": {
                        "adults": ["adult"],
                        "nombre_enfants": {"1978-12": 1},
                    }
                },
            },
        )
        simulation.calculate("allocations_familiales", "1978-12")
