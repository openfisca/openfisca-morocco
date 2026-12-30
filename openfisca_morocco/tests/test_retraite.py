"""Pensions CNSS et RCAR : montants, plafonds et gating temporel."""

import pytest
from openfisca_core.errors import ParameterNotFoundError
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()
PERIOD = "2026-01"


def _person(period=PERIOD, **inputs):
    situation = {
        "persons": {
            "Assure": {
                name: {period if kind != "year" else period[:4]: value}
                for name, (kind, value) in inputs.items()
            }
        }
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def _birth(age, period=PERIOD):
    year = int(period[:4]) - age
    return ("month", f"{year}-01-01")


def _value(simulation, variable, period=PERIOD):
    return float(simulation.calculate(variable, period)[0])


def test_vieillesse_full_career_is_capped_at_70_percent():
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 14400),
        salaire_moyen_reference_retraite=("month", 6000),
    )
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(4200)


def test_vieillesse_short_career_gets_the_base_rate():
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 3000),
    )
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(1500)


def test_vieillesse_one_216_day_tranche_adds_one_point():
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 3456),
        salaire_moyen_reference_retraite=("month", 3000),
    )
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(1530)


def test_vieillesse_requires_both_age_and_duration():
    too_young = _person(
        birth=_birth(59),
        duree_assurance_retraite=("year", 14400),
        salaire_moyen_reference_retraite=("month", 6000),
    )
    too_short = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 1319),
        salaire_moyen_reference_retraite=("month", 6000),
    )
    assert _value(too_young, "pension_vieillesse_cnss") == 0
    assert _value(too_short, "pension_vieillesse_cnss") == 0


def test_minimum_pension_floors_a_low_pension():
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 100),
    )
    minimum = SYSTEM.parameters(PERIOD).retraite.cnss.minimum_mensuel
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(minimum)


def test_invalidite_requires_108_days_in_the_last_twelve_months():
    enough = _person(
        birth=_birth(40),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        salaire_moyen_reference_retraite=("month", 2000),
    )
    not_enough = _person(
        birth=_birth(40),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 107),
        salaire_moyen_reference_retraite=("month", 2000),
    )
    assert _value(enough, "pension_invalidite_cnss") == pytest.approx(1000)
    assert _value(not_enough, "pension_invalidite_cnss") == 0


def test_invalidite_accident_waives_the_duration_condition():
    simulation = _person(
        birth=_birth(40),
        invalidite_reconnue=("month", True),
        invalidite_origine_accident=("month", True),
        duree_assurance_retraite=("year", 10),
        salaire_moyen_reference_retraite=("month", 2000),
    )
    assert _value(simulation, "pension_invalidite_cnss") == pytest.approx(1000)


def test_invalidite_third_person_adds_ten_percent_of_the_salary():
    simulation = _person(
        birth=_birth(40),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        assistance_tierce_personne=("month", True),
        salaire_moyen_reference_retraite=("month", 2000),
    )
    assert _value(simulation, "pension_invalidite_cnss") == pytest.approx(1200)


def test_survivants_spouse_and_orphans_are_capped_at_the_deceased_pension():
    simulation = _person(
        period="2004-10",
        pension_reference_survivants=("month", 3000),
        nombre_conjoints_survivants=("month", 1),
        nombre_orphelins_pere_et_mere=("month", 1),
        nombre_orphelins_pere_ou_mere=("month", 1),
    )
    # 50 % + 50 % + 25 % = 125 %, reduced proportionally to 100 % (art. 61,
    # still in force until the loi 17-02 of 8 November 2004).
    assert _value(
        simulation, "pension_survivants_cnss", period="2004-10"
    ) == pytest.approx(3000)


def test_survivants_below_the_cap_keep_their_shares():
    simulation = _person(
        period="2004-10",
        pension_reference_survivants=("month", 3000),
        nombre_conjoints_survivants=("month", 1),
        nombre_orphelins_pere_ou_mere=("month", 1),
    )
    assert _value(
        simulation, "pension_survivants_cnss", period="2004-10"
    ) == pytest.approx(2250)


def test_rcar_normal_pension():
    simulation = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
    )
    assert _value(simulation, "pension_retraite_rcar") == pytest.approx(6000)


def test_rcar_proportional_pension_has_no_flat_abatement():
    # Dahir 1-77-216 art. 21 (BO 3389 bis p. 1248): 2 % per year at age 60, no 30 % penalty.
    simulation = _person(
        type_liquidation_rcar=("year", "proportionnelle"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 21),
        age_liquidation_rcar=("year", 60),
    )
    assert _value(simulation, "pension_retraite_rcar") == pytest.approx(4200)


def test_rcar_early_pension_historical_1977_vs_2021_decree():
    # Before Décret 2-20-935 (2021-08-19): 0.4 %/month (max 24 %).
    sim_2020 = _person(
        period="2020-01",
        type_liquidation_rcar=("year", "anticipee"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 55),
    )
    # 60 months * 0.4 % = 24 % reduction on 6 000 DH/month -> 4 560 DH.
    assert _value(sim_2020, "pension_retraite_rcar", period="2020-01") == pytest.approx(
        4560
    )
    # From 2021-08-19 (Décret 2-20-935 art. 33): 0.5 %/month capped at 30 %.
    sim_2022 = _person(
        period="2022-01",
        type_liquidation_rcar=("year", "anticipee"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 55),
    )
    # 60 months * 0.5 % = 30 % cap on 6 000 DH/month -> 4 200 DH.
    assert _value(sim_2022, "pension_retraite_rcar", period="2022-01") == pytest.approx(
        4200
    )


def test_cnss_survivants_duree_minimum_jours_loi_02_24():
    pre = SYSTEM.parameters("2022-12-01").retraite.cnss.survivants
    post = SYSTEM.parameters("2023-01-01").retraite.cnss.survivants
    assert pre.duree_minimum_jours == 3240
    assert post.duree_minimum_jours == 1320


def test_rcar_and_survivants_negative_inputs_clamped():
    rcar_neg = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", -120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
    )
    surv_neg = _person(
        pension_reference_survivants=("month", -3000),
        nombre_conjoints_survivants=("month", 1),
    )
    # The negative SAMCR is clamped to 0; the 30-year pension is then raised
    # to the legal minimum (1 500 DH from 2018, loi 96-15, art. 35 bis).
    assert _value(rcar_neg, "pension_retraite_rcar") == 1500
    assert _value(surv_neg, "pension_survivants_cnss") == 0


def test_rcar_early_pension_is_reduced_half_a_point_per_month():
    simulation = _person(
        type_liquidation_rcar=("year", "anticipee"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 58),
    )
    # 24 months early: 12 % reduction on 72 000 DH a year.
    assert _value(simulation, "pension_retraite_rcar") == pytest.approx(5280)


def test_rcar_invalidity_counts_the_years_left_until_60_and_caps_at_60_percent():
    simulation = _person(
        type_liquidation_rcar=("year", "invalidite"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 10),
        age_liquidation_rcar=("year", 50),
    )
    # 2 % x (10 + 10) = 40 %, below the 60 % cap.
    assert _value(simulation, "pension_retraite_rcar") == pytest.approx(4000)


def test_rcar_invalidity_cap():
    simulation = _person(
        type_liquidation_rcar=("year", "invalidite"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 25),
        age_liquidation_rcar=("year", 55),
    )
    # 2 % x (25 + 5) = 60 %, exactly at the cap.
    assert _value(simulation, "pension_retraite_rcar") == pytest.approx(6000)


def test_rcar_below_three_years_pays_no_pension():
    simulation = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 2),
        age_liquidation_rcar=("year", 60),
    )
    assert _value(simulation, "pension_retraite_rcar") == 0


def test_revalorisation_parameters_are_dated():
    revalorisation = SYSTEM.parameters("2020-01-01").retraite.cnss.revalorisation_2020
    assert revalorisation.taux == pytest.approx(0.05)
    assert revalorisation.minimum_mensuel == 100


def test_a_period_before_the_dahir_raises_instead_of_guessing():
    with pytest.raises(ParameterNotFoundError):
        _ = SYSTEM.parameters("1970-01-01").retraite.cnss.vieillesse.taux_base


@pytest.mark.parametrize(
    ("jours", "expected_taux", "expected_min"),
    [
        (1320, 0.2037, 600),
        (1704, 0.2630, 600),
        (1705, 0.2631, 700),
        (2088, 0.3222, 700),
        (2089, 0.3224, 800),
        (2472, 0.3815, 800),
        (2473, 0.3816, 900),
        (2856, 0.4407, 900),
        (2857, 0.4409, 1000),
        (3239, 0.4998, 1000),
        (3240, 0.5000, 1000),
    ],
)
def test_vieillesse_proportionnelle_taux_et_minimum_tranches(
    jours, expected_taux, expected_min
):
    high_sal = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", jours),
        salaire_moyen_reference_retraite=("month", 6000),
    )
    low_sal = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", jours),
        salaire_moyen_reference_retraite=("month", 100),
    )
    assert _value(high_sal, "pension_vieillesse_cnss") == pytest.approx(
        6000 * expected_taux, abs=0.01
    )
    assert _value(low_sal, "pension_vieillesse_cnss") == pytest.approx(
        expected_min, abs=0.01
    )


def test_vieillesse_art13_exclusion():
    excluded = _person(
        birth=("eternity", "1962-12-31"),
        duree_assurance_retraite=("year", 2000),
        salaire_moyen_reference_retraite=("month", 4000),
    )
    eligible_born_1963 = _person(
        birth=("eternity", "1963-01-01"),
        duree_assurance_retraite=("year", 2000),
        salaire_moyen_reference_retraite=("month", 4000),
    )
    excluded_full_career = _person(
        birth=("eternity", "1962-12-31"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 100),
    )
    assert _value(excluded, "pension_vieillesse_cnss") == 0
    assert _value(eligible_born_1963, "pension_vieillesse_cnss") > 0
    assert _value(excluded_full_career, "pension_vieillesse_cnss") == pytest.approx(
        1000
    )


def test_pre_2023_boundary_and_invalidite_minimum():
    pre_short = _person(
        birth=("eternity", "1962-01-01"),
        duree_assurance_retraite=("year", 3239),
        salaire_moyen_reference_retraite=("month", 4000),
        period="2022-12",
    )
    pre_full_low = _person(
        birth=("eternity", "1962-01-01"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 100),
        period="2022-12",
    )
    inv_2022 = _person(
        birth=("eternity", "1982-01-01"),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        salaire_moyen_reference_retraite=("month", 100),
        period="2022-12",
    )
    inv_2026 = _person(
        birth=_birth(40),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        salaire_moyen_reference_retraite=("month", 100),
    )
    assert pre_short.calculate("pension_vieillesse_cnss", "2022-12")[0] == 0
    assert pre_full_low.calculate("pension_vieillesse_cnss", "2022-12")[
        0
    ] == pytest.approx(1000)
    assert inv_2022.calculate("pension_invalidite_cnss", "2022-12")[0] == pytest.approx(
        1000
    )
    assert _value(inv_2026, "pension_invalidite_cnss") == pytest.approx(1000)


def test_vieillesse_adversarial_negative_inputs():
    neg_sal = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 2000),
        salaire_moyen_reference_retraite=("month", -500),
    )
    neg_jours = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", -100),
        salaire_moyen_reference_retraite=("month", 5000),
    )
    assert _value(neg_sal, "pension_vieillesse_cnss") == pytest.approx(700)
    assert _value(neg_jours, "pension_vieillesse_cnss") == 0


@pytest.mark.parametrize(
    ("period", "expected_annuel", "expected_mensuel"),
    [
        ("1978-01-13", 36_000, 3_000),
        ("1982-01-01", 42_000, 3_500),
        ("2000-01-01", 118_800, 9_900),
        ("2010-01-01", 165_600, 13_800),
        ("2021-01-01", 229_020, 19_085),
        ("2024-01-01", 245_280, 20_440),
        ("2025-01-01", 257_328, 21_444),
    ],
)
def test_rcar_salaire_plafond_history(period, expected_annuel, expected_mensuel):
    rcar = SYSTEM.parameters(period).retraite.rcar
    assert rcar.multiplicateur_plafond == 4
    assert rcar.salaire_plafond_annuel == expected_annuel
    assert rcar.salaire_plafond_mensuel == expected_mensuel
    assert rcar.salaire_plafond_annuel == 12 * rcar.salaire_plafond_mensuel


def test_rcar_pension_caps_samcr_at_salaire_plafond():
    # In 2025, salaire_plafond_annuel = 257 328 DH (21 444 DH/month).
    # With 30 years (60 %), a 400 000 DH SAMCR is capped at 257 328 * 60 % / 12 = 12 866.40 DH.
    sim_2025 = _person(
        period="2025-01",
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 400_000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
    )
    assert _value(sim_2025, "pension_retraite_rcar", period="2025-01") == pytest.approx(
        12_866.40
    )
    # In 1978 (first full month after 1978-01-13), salaire_plafond_annuel = 36 000 DH -> 1 800 DH.
    sim_1978 = _person(
        period="1978-02",
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 100_000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
    )
    assert _value(sim_1978, "pension_retraite_rcar", period="1978-02") == pytest.approx(
        1_800.0
    )


def test_cnss_vieillesse_no_minimum_before_1996_and_minimum_from_1996():
    # Loi n° 18-96 and décret n° 2-96-318: the 500 DH minimum starts 1996-01-01.
    pre = _person(
        period="1995-12",
        birth=_birth(60, period="1995-12"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 600),
    )
    post = _person(
        period="1996-01",
        birth=_birth(60, period="1996-01"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 600),
    )
    assert _value(pre, "pension_vieillesse_cnss", period="1995-12") == pytest.approx(
        300
    )
    assert _value(post, "pension_vieillesse_cnss", period="1996-01") == pytest.approx(
        500
    )


def test_cnss_invalidite_no_minimum_before_1996_and_minimum_from_1996():
    # Loi n° 18-96 and décret n° 2-96-318: the 500 DH minimum starts 1996-01-01.
    pre = _person(
        period="1995-12",
        birth=_birth(40, period="1995-12"),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        salaire_moyen_reference_retraite=("month", 600),
    )
    post = _person(
        period="1996-01",
        birth=_birth(40, period="1996-01"),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        salaire_moyen_reference_retraite=("month", 600),
    )
    assert _value(pre, "pension_invalidite_cnss", period="1995-12") == pytest.approx(
        300
    )
    assert _value(post, "pension_invalidite_cnss", period="1996-01") == pytest.approx(
        500
    )


def test_cnss_and_rcar_effective_date_boundaries():
    cnss = SYSTEM.parameters.retraite.cnss
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("1972-09-30").vieillesse.age_legal
    assert cnss("1972-10-01").vieillesse.age_legal == 60
    assert cnss("1996-01-01").minimum_mensuel == 500
    assert cnss("2008-07-01").minimum_mensuel == 600
    assert cnss("2011-07-01").minimum_mensuel == 1000

    rcar = SYSTEM.parameters.retraite.rcar
    with pytest.raises(ParameterNotFoundError):
        _ = rcar("1978-01-12").age_legal
    assert rcar("1978-01-13").age_legal == 60
    assert rcar("1978-01-13").reduction_anticipation_par_mois == pytest.approx(0.004)
    assert rcar("1978-01-13").reduction_anticipation_maximum == pytest.approx(0.24)
    assert rcar("2021-08-19").reduction_anticipation_par_mois == pytest.approx(0.005)
    assert rcar("2021-08-19").reduction_anticipation_maximum == pytest.approx(0.3)
    with pytest.raises(ParameterNotFoundError):
        _ = rcar("1978-05-16").taux_capitalisation_pecule
    assert rcar("1978-05-17").taux_capitalisation_pecule == pytest.approx(0.0475)


# ---------------------------------------------------------------------------
# Revalorisation CNSS 2002 / 2020 and RCAR annual rate (#258)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("salaire", "jours", "expected"),
    [
        (2000, 3240, 1100),  # base 1 000 DH + plancher 100 DH (5 % = 50 DH)
        (6000, 3240, 3150),  # base 3 000 DH + 5 % (150 DH)
        (6000, 14400, 4410),  # base 4 200 DH (70 %) + 5 %
    ],
)
def test_cnss_revalorisation_2020_percentage_and_floor(salaire, jours, expected):
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", jours),
        salaire_moyen_reference_retraite=("month", salaire),
        pension_cnss_servie_avant_2020=("month", True),
    )
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(expected)


def test_cnss_revalorisation_2020_date_boundary_and_default_flag():
    base = {
        "birth": _birth(60, period="2019-12"),
        "duree_assurance_retraite": ("year", 3240),
        "salaire_moyen_reference_retraite": ("month", 3000),
        "pension_cnss_servie_avant_2020": ("month", True),
    }
    before = _person(period="2019-12", **base)
    after = _person(
        period="2020-01",
        birth=_birth(60, period="2020-01"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 3000),
        pension_cnss_servie_avant_2020=("month", True),
    )
    default_flag = _person(
        period="2020-01",
        birth=_birth(60, period="2020-01"),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 3000),
    )
    assert _value(before, "pension_vieillesse_cnss", period="2019-12") == pytest.approx(
        1500
    )
    assert _value(after, "pension_vieillesse_cnss", period="2020-01") == pytest.approx(
        1600
    )
    assert _value(
        default_flag, "pension_vieillesse_cnss", period="2020-01"
    ) == pytest.approx(1500)


def test_cnss_revalorisation_2002_and_2020_are_chained():
    simulation = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 3000),
        pension_cnss_servie_avant_2002=("month", True),
        pension_cnss_servie_avant_2020=("month", True),
    )
    # 1 500 + 100 = 1 600 ; + max(5 % × 1 600, 100) = 1 700.
    assert _value(simulation, "pension_vieillesse_cnss") == pytest.approx(1700)


def test_cnss_revalorisation_does_not_uplift_a_zero_entitlement():
    simulation = _person(
        birth=_birth(59),
        duree_assurance_retraite=("year", 3240),
        salaire_moyen_reference_retraite=("month", 3000),
        pension_cnss_servie_avant_2002=("month", True),
        pension_cnss_servie_avant_2020=("month", True),
    )
    survivor = _person(
        pension_reference_survivants=("month", 0),
        nombre_conjoints_survivants=("month", 1),
        pension_reference_survivants_servie_avant_2002=("month", True),
        pension_reference_survivants_servie_avant_2020=("month", True),
    )
    assert _value(simulation, "pension_vieillesse_cnss") == 0
    assert _value(survivor, "pension_survivants_cnss") == 0


def test_cnss_invalidite_third_person_uplift_applies_after_majoration():
    simulation = _person(
        period="2002-07",
        birth=_birth(40, period="2002-07"),
        invalidite_reconnue=("month", True),
        duree_assurance_retraite=("year", 1080),
        jours_assurance_douze_mois_invalidite=("year", 108),
        assistance_tierce_personne=("month", True),
        salaire_moyen_reference_retraite=("month", 2000),
        pension_cnss_servie_avant_2002=("month", True),
    )
    # Base 2 000 × (50 % + 10 %) = 1 200, puis +100 = 1 300.
    assert _value(simulation, "pension_invalidite_cnss", period="2002-07") == (
        pytest.approx(1300)
    )


def test_cnss_2023_proportional_tier_still_applies_with_revalorisation():
    proportional = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 1320),
        salaire_moyen_reference_retraite=("month", 4000),
        pension_cnss_servie_avant_2002=("month", True),
    )
    minimum = _person(
        birth=_birth(60),
        duree_assurance_retraite=("year", 1320),
        salaire_moyen_reference_retraite=("month", 100),
        pension_cnss_servie_avant_2002=("month", True),
        pension_cnss_servie_avant_2020=("month", True),
    )
    # 4 000 × 0,2037 = 814,80 ; +100 = 914,80.
    assert _value(proportional, "pension_vieillesse_cnss") == pytest.approx(914.80)
    # Base au minimum de 600 DH (tranche 1 320–1 704 jours) : +100 puis
    # +max(5 % × 700, 100) = 800.
    assert _value(minimum, "pension_vieillesse_cnss") == pytest.approx(800)


def test_cnss_survivants_revalorisation_applies_before_shares():
    before_shares = _person(
        pension_reference_survivants=("month", 3000),
        nombre_conjoints_survivants=("month", 1),
        nombre_orphelins_pere_ou_mere=("month", 1),
        pension_reference_survivants_servie_avant_2002=("month", True),
        pension_reference_survivants_servie_avant_2020=("month", True),
    )
    capped = _person(
        pension_reference_survivants=("month", 3000),
        nombre_conjoints_survivants=("month", 1),
        nombre_orphelins_pere_et_mere=("month", 1),
        nombre_orphelins_pere_ou_mere=("month", 1),
        pension_reference_survivants_servie_avant_2002=("month", True),
        pension_reference_survivants_servie_avant_2020=("month", True),
    )
    # Référence 3 000 -> +100 -> 3 100 -> +5 % (155) = 3 255.
    # Parts 0,75 : 3 255 × 0,75 = 2 441,25 (et non 2 467,50 si on revalorisait
    # après répartition).
    assert _value(before_shares, "pension_survivants_cnss") == pytest.approx(2441.25)
    # Conjoint 50 % + orphelins 50 % (« pour l'ensemble des orphelins », loi
    # 17-02, art. 60 nouveau) : 3 255 × 100 %, sans plafond (art. 61 abrogé).
    assert _value(capped, "pension_survivants_cnss") == pytest.approx(3255)


def test_revalorisation_2002_parameter_and_2020_unchanged():
    cnss = SYSTEM.parameters.retraite.cnss
    assert cnss("2001-07-01").revalorisation_2002.montant_mensuel == 100
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("2001-06-30").revalorisation_2002.montant_mensuel
    revalorisation_2020 = cnss("2020-01-01").revalorisation_2020
    assert revalorisation_2020.taux == pytest.approx(0.05)
    assert revalorisation_2020.minimum_mensuel == 100
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("2019-12-31").revalorisation_2020.taux


def test_cnss_old_age_revalorisation_2002_boundaries_and_default():
    def simulation_at(period, flag):
        return _person(
            period=period,
            birth=_birth(60, period=period),
            duree_assurance_retraite=("year", 3240),
            salaire_moyen_reference_retraite=("month", 3000),
            pension_cnss_servie_avant_2002=("month", flag),
        )

    assert _value(
        simulation_at("2001-06", True), "pension_vieillesse_cnss", period="2001-06"
    ) == pytest.approx(1500)
    assert _value(
        simulation_at("2001-07", True), "pension_vieillesse_cnss", period="2001-07"
    ) == pytest.approx(1600)
    assert _value(
        simulation_at("2002-03", True), "pension_vieillesse_cnss", period="2002-03"
    ) == pytest.approx(1600)
    # Statut historique : la pension servie avant avril 2002 reste majorée.
    assert _value(
        simulation_at("2002-04", True), "pension_vieillesse_cnss", period="2002-04"
    ) == pytest.approx(1600)
    # Une pension nouvellement liquidée en 2002-04 (drapeau faux) reste à 1 500.
    assert _value(
        simulation_at("2002-04", False), "pension_vieillesse_cnss", period="2002-04"
    ) == pytest.approx(1500)
    assert _value(
        simulation_at("2026-01", True), "pension_vieillesse_cnss", period="2026-01"
    ) == pytest.approx(1600)


def test_rcar_taux_revalorisation_annuel_formula_and_guards():
    def rate(growth, inflation, period="2026"):
        simulation = _person(
            period=f"{period}-01",
            croissance_salaire_annuel_moyen_regime_rcar=("year", growth),
            inflation_annuelle_rcar=("year", inflation),
        )
        return float(simulation.calculate("taux_revalorisation_annuel_rcar", period)[0])

    assert rate(0.03, 0.02) == pytest.approx(0.02)
    assert rate(0.06, 0.02) == pytest.approx(0.02)
    assert rate(0.015, 0.02) == pytest.approx(0.01)
    assert rate(-0.03, 0.02) == pytest.approx(0.0)
    assert rate(0.03, -0.01) == pytest.approx(0.0)
    assert rate(0.0, 0.0) == pytest.approx(0.0)
    # Avant 2022 : 0 sans accès au paramètre (point à vérifier sur 2021).
    assert rate(0.03, 0.02, period="2021") == pytest.approx(0.0)


def test_rcar_revalorisation_opt_in_applies_before_plafond():
    with_flag = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
        appliquer_revalorisation_annuelle_samcr_rcar=("year", True),
        croissance_salaire_annuel_moyen_regime_rcar=("year", 0.03),
        inflation_annuelle_rcar=("year", 0.02),
    )
    without_flag = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
        croissance_salaire_annuel_moyen_regime_rcar=("year", 0.03),
        inflation_annuelle_rcar=("year", 0.02),
    )
    capped = _person(
        period="2025-01",
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 400000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
        appliquer_revalorisation_annuelle_samcr_rcar=("year", True),
        croissance_salaire_annuel_moyen_regime_rcar=("year", 0.03),
        inflation_annuelle_rcar=("year", 0.02),
    )
    negative_rate = _person(
        type_liquidation_rcar=("year", "normale"),
        salaire_annuel_moyen_carriere_rcar=("year", 120000),
        annees_services_valables_rcar=("year", 30),
        age_liquidation_rcar=("year", 60),
        appliquer_revalorisation_annuelle_samcr_rcar=("year", True),
        croissance_salaire_annuel_moyen_regime_rcar=("year", -0.03),
        inflation_annuelle_rcar=("year", 0.02),
    )
    assert _value(with_flag, "pension_retraite_rcar") == pytest.approx(6120)
    assert _value(without_flag, "pension_retraite_rcar") == pytest.approx(6000)
    # 400 000 × 1,02 = 408 000, plafonné à 257 328 en 2025.
    assert _value(capped, "pension_retraite_rcar", period="2025-01") == pytest.approx(
        12866.40
    )
    # Taux négatif ramené à 0 par le plancher.
    assert _value(negative_rate, "pension_retraite_rcar") == pytest.approx(6000)


def test_cnss_and_rcar_revalorisation_are_vectorized():
    cnss_situation = {
        "persons": {
            "sans_drapeau": {
                "birth": {"2026-01": "1966-01-01"},
                "duree_assurance_retraite": {"2026": 3240},
                "salaire_moyen_reference_retraite": {"2026-01": 3000},
            },
            "avant_2002": {
                "birth": {"2026-01": "1966-01-01"},
                "duree_assurance_retraite": {"2026": 3240},
                "salaire_moyen_reference_retraite": {"2026-01": 3000},
                "pension_cnss_servie_avant_2002": {"2026-01": True},
            },
            "avant_2020": {
                "birth": {"2026-01": "1966-01-01"},
                "duree_assurance_retraite": {"2026": 3240},
                "salaire_moyen_reference_retraite": {"2026-01": 3000},
                "pension_cnss_servie_avant_2002": {"2026-01": True},
                "pension_cnss_servie_avant_2020": {"2026-01": True},
            },
        }
    }
    cnss_simulation = SimulationBuilder().build_from_dict(SYSTEM, cnss_situation)
    cnss_values = cnss_simulation.calculate("pension_vieillesse_cnss", "2026-01")
    assert sorted(cnss_values.tolist()) == pytest.approx([1500, 1600, 1700])

    rcar_situation = {
        "persons": {
            "sans_drapeau": {
                "type_liquidation_rcar": {"2026": "normale"},
                "salaire_annuel_moyen_carriere_rcar": {"2026": 120000},
                "annees_services_valables_rcar": {"2026": 30},
                "age_liquidation_rcar": {"2026": 60},
            },
            "avec_drapeau": {
                "type_liquidation_rcar": {"2026": "normale"},
                "salaire_annuel_moyen_carriere_rcar": {"2026": 120000},
                "annees_services_valables_rcar": {"2026": 30},
                "age_liquidation_rcar": {"2026": 60},
                "appliquer_revalorisation_annuelle_samcr_rcar": {"2026": True},
                "croissance_salaire_annuel_moyen_regime_rcar": {"2026": 0.03},
                "inflation_annuelle_rcar": {"2026": 0.02},
            },
        }
    }
    rcar_simulation = SimulationBuilder().build_from_dict(SYSTEM, rcar_situation)
    rcar_values = rcar_simulation.calculate("pension_retraite_rcar", "2026-01")
    assert sorted(rcar_values.tolist()) == pytest.approx([6000, 6120])
