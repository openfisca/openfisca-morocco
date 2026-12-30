"""Code du travail — prime d'ancienneté, indemnité de licenciement et SMIG."""

import pytest
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

TBS = CountryTaxBenefitSystem()


def simulate(person, period="2025-01"):
    return SimulationBuilder().build_from_dict(TBS, {"persons": {"worker": person}})


@pytest.mark.parametrize(
    ("anciennete", "taux"),
    [
        (1.99, 0.0),
        (2, 0.05),
        (4.99, 0.05),
        (5, 0.10),
        (11.99, 0.10),
        (12, 0.15),
        (19.99, 0.15),
        (20, 0.20),
        (24.99, 0.20),
        (25, 0.25),
    ],
)
def test_seniority_bonus_rate_at_each_threshold(anciennete, taux):
    simulation = simulate(
        {
            "salaire_de_base": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": anciennete},
        }
    )

    assert simulation.calculate("prime_anciennete_legale", "2025-01")[
        0
    ] == pytest.approx(6000 * taux, abs=0.01)


@pytest.mark.parametrize(
    ("anciennete", "heures"),
    [
        (0.49, 0),
        (0.5, 96),
        (5, 480),
        (6, 624),
        (10, 1200),
        (11, 1392),
        (15, 2160),
        (16, 2400),
        (21, 3600),
        (26, 4800),
    ],
)
def test_severance_hours_per_bracket(anciennete, heures):
    # Set the gross salary directly so the seniority bonus does not change the
    # hourly reference; this isolates the article 53 hour schedule.
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": anciennete},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    hourly = 6000 / 191
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(heures * hourly, abs=0.05)


def test_severance_requires_six_months_and_a_non_fault_dismissal():
    for anciennete, sans_faute, expected in [
        (0.49, True, 0),
        (0.5, True, 96 * 6000 / 191),
        (6, False, 0),
    ]:
        simulation = simulate(
            {
                "salaire_brut_global": {"2025-01": 6000},
                "anciennete_annees": {"2025-01": anciennete},
                "licenciement_sans_faute": {"2025-01": sans_faute},
            }
        )
        assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
            0
        ] == pytest.approx(expected, abs=0.05)


def test_severance_is_floored_at_the_smig():
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 2000},
            "anciennete_annees": {"2025-01": 1},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(96 * 17.10, abs=0.05)

    simulation = simulate(
        {
            "salaire_brut_global": {"2026-01": 3000},
            "anciennete_annees": {"2026-01": 1},
            "licenciement_sans_faute": {"2026-01": True},
        }
    )
    assert simulation.calculate("indemnite_licenciement_legale", "2026-01")[
        0
    ] == pytest.approx(96 * 17.92, abs=0.05)


def test_smig_compliance_threshold():
    for period, salary, expected in [
        ("2025-01", 3266.10, True),
        ("2025-01", 3266.09, False),
        ("2026-01", 3422.72, True),
        ("2026-01", 3422.71, False),
    ]:
        simulation = simulate(
            {"salaire_brut_global": {period: salary}},
            period=period,
        )
        assert (
            bool(simulation.calculate("salaire_conforme_smig", period)[0]) is expected
        )


def test_smig_compliance_with_annual_inputs():
    # Annual inputs are divided by twelve and stored as float32; at the exact
    # centime the division can land a fraction below the SMIG. The compliance
    # check must still return the published verdict.
    for year, monthly, expected in [
        ("2025", 3266.10, True),
        ("2025", 3266.09, False),
        ("2026", 3422.72, True),
        ("2026", 3422.71, False),
    ]:
        simulation = simulate({"salaire_brut_global": {year: monthly * 12}})
        assert (
            bool(simulation.calculate("salaire_conforme_smig", f"{year}-01")[0])
            is expected
        )

    simulation = simulate({"salaire_de_base": {"2025": 3266.10 * 12}})
    assert simulation.calculate("salaire_brut_global", "2025-01")[0] == pytest.approx(
        3266.10, abs=0.001
    )
    assert bool(simulation.calculate("salaire_conforme_smig", "2025-01")[0]) is True


def test_gross_salary_includes_the_legal_seniority_bonus():
    simulation = simulate(
        {
            "salaire_de_base": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": 3},
        }
    )
    assert simulation.calculate("prime_anciennete_legale", "2025-01")[
        0
    ] == pytest.approx(300, abs=0.01)
    assert simulation.calculate("salaire_brut_global", "2025-01")[0] == pytest.approx(
        6300, abs=0.01
    )


def test_direct_gross_salary_input_bypasses_the_bonus_formula():
    # Documented override: an explicit salaire_brut_global wins over the
    # formula, so the caller must include the bonus in that input.
    simulation = simulate(
        {
            "salaire_de_base": {"2025-01": 6000},
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": 3},
        }
    )
    assert simulation.calculate("prime_anciennete_legale", "2025-01")[
        0
    ] == pytest.approx(300, abs=0.01)
    assert simulation.calculate("salaire_brut_global", "2025-01")[0] == pytest.approx(
        6000, abs=0.01
    )


def test_annual_base_salary_is_divided_before_the_bonus():
    simulation = simulate(
        {
            "salaire_de_base": {"2025": 72000},
            "anciennete_annees": {"2025-01": 3},
        }
    )
    assert simulation.calculate("salaire_de_base", "2025-01")[0] == pytest.approx(
        6000, abs=0.01
    )
    assert simulation.calculate("prime_anciennete_legale", "2025-01")[
        0
    ] == pytest.approx(300, abs=0.01)


def test_labor_code_before_july_2004_raises():
    simulation = simulate(
        {
            "salaire_de_base": {"2004-06": 6000},
            "anciennete_annees": {"2004-06": 3},
        }
    )
    with pytest.raises(ValueError, match="only modelled from July 2004"):
        simulation.calculate("prime_anciennete_legale", "2004-06")


@pytest.mark.parametrize(
    "period", ["2004-07", "2015-07", "2022-09", "2025-01", "2026-01"]
)
def test_monthly_smig_is_the_hourly_rate_times_191(period):
    params = TBS.parameters(period).marche_travail.smig
    assert params.smig_mensuel == pytest.approx(
        round(params.smig_horaire * params.heures_mensuelles, 2), abs=0.01
    )


@pytest.mark.parametrize(
    ("period", "expected_daily"),
    [
        ("2004-06-07", 47.77),
        ("2004-07-01", 50.00),
        ("2008-07-01", 52.50),
        ("2009-07-01", 55.12),
        ("2011-07-01", 60.63),
        ("2012-07-01", 63.39),
        ("2014-07-01", 66.56),
        ("2015-07-01", 69.73),
        ("2019-07-01", 73.22),
        ("2020-07-01", 76.70),
        ("2022-09-01", 84.37),
        ("2023-09-01", 88.58),
        ("2025-03-01", 88.58),
        ("2025-04-01", 93.00),
        ("2026-03-01", 93.00),
        ("2026-04-01", 97.44),
    ],
)
def test_smag_schedule_and_26_day_monthly_equivalent(period, expected_daily):
    params = TBS.parameters(period).marche_travail.smag
    assert params.jours_mensuels == 26
    assert params.smag_journalier == pytest.approx(expected_daily, abs=0.001)
    assert params.smag_mensuel == pytest.approx(round(expected_daily * 26, 2), abs=0.01)


def test_salaire_conforme_smag_excludes_benefits_in_kind_art_357():
    # April 2026 SMAG mensuel = 97.44 * 26 = 2,533.44 DH.
    # Cash wage 2,400 + benefits in kind 300 = 2,700 gross, but art. 357
    # excludes benefits in kind from agricultural minimum-wage compliance.
    non_compliant = simulate(
        {
            "salaire_de_base": {"2026-04": 2400},
            "avantages_en_nature": {"2026-04": 300},
            "secteur_agricole": {"2026-04": True},
        }
    )
    assert not bool(non_compliant.calculate("salaire_conforme_smag", "2026-04")[0])

    # Exact cash compliance in March 2026 (93.00 * 26 = 2,418.00) vs April 2026 (2,533.44).
    march = simulate({"salaire_brut_global": {"2026-03": 2418.00}})
    april = simulate({"salaire_brut_global": {"2026-04": 2418.00}})
    assert bool(march.calculate("salaire_conforme_smag", "2026-03")[0])
    assert not bool(april.calculate("salaire_conforme_smag", "2026-04")[0])


def test_smig_textile_historical_series_and_convergence():
    assert (
        TBS.parameters(
            "2008-07-01"
        ).marche_travail.smig_textile.regime_derogatoire_en_vigueur
        == 1
    )
    assert TBS.parameters(
        "2008-07-01"
    ).marche_travail.smig_textile.smig_textile_horaire == pytest.approx(9.90)
    # Decree 2-08-292 art. 3: annual steps on 1 July; decree 2.11.247 art. 3:
    # steps on 1 July and 1 December 2011-2013.
    for date, rate in (
        ("2009-06-30", 9.90),
        ("2009-07-01", 10.14),
        ("2010-07-01", 10.39),
        ("2011-06-30", 10.39),
        ("2011-07-01", 10.91),
        ("2011-12-01", 11.17),
        ("2012-07-01", 11.44),
        ("2012-12-01", 11.70),
        ("2013-07-01", 11.97),
        ("2013-12-01", 12.24),
    ):
        assert TBS.parameters(
            date
        ).marche_travail.smig_textile.smig_textile_horaire == pytest.approx(rate)
    assert (
        TBS.parameters(
            "2014-07-01"
        ).marche_travail.smig_textile.regime_derogatoire_en_vigueur
        == 0
    )
    assert (
        TBS.parameters("2014-07-01").marche_travail.smig_textile.smig_textile_horaire
        == 0.0
    )


# --- Indemnité de licenciement : moyenne des 52 semaines et art. 57 ---------


def _twelve_months(year, base=6000, overrides=None):
    overrides = overrides or {}
    return {f"{year}-{month:02d}": overrides.get(month, base) for month in range(1, 13)}


def test_severance_constant_pay_uses_the_52_week_average():
    months = _twelve_months(2024, 6000)
    simulation = simulate(
        {
            "salaire_brut_global": {**months, "2025-01": 6000},
            "anciennete_annees": {"2025-01": 1},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    assert simulation.calculate("salaire_moyen_52_semaines", "2025-01")[
        0
    ] == pytest.approx(6000, abs=0.01)
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(96 * 6000 / 191, abs=0.05)


def test_severance_variable_pay_averages_the_12_prior_months():
    months = _twelve_months(2024, 6000, {6: 12000})
    simulation = simulate(
        {
            "salaire_brut_global": {**months, "2025-01": 18000},
            "anciennete_annees": {"2025-01": 1},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    # Eleven months at 6 000 and one at 12 000: 6 500. The termination month's
    # 18 000 does not enter the 52-week average.
    assert simulation.calculate("salaire_moyen_52_semaines", "2025-01")[
        0
    ] == pytest.approx(6500, abs=0.01)
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(96 * 6500 / 191, abs=0.05)


def test_severance_base_excludes_benefits_in_kind_and_expense_allowances_art_57():
    months = {
        **{f"2024-{m:02d}": 6000 for m in range(1, 13)},
        "2025-01": 6000,
    }
    simulation = simulate(
        {
            "salaire_brut_global": months,
            "avantages_en_nature": {**months, "2025-01": 500},
            "indemnite_frais_professionnels": {**months, "2025-01": 300},
            "anciennete_annees": {"2025-01": 1},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    assert simulation.calculate("assiette_indemnite_licenciement", "2025-01")[
        0
    ] == pytest.approx(5200, abs=0.01)
    assert simulation.calculate("salaire_moyen_52_semaines", "2025-01")[
        0
    ] == pytest.approx(5200, abs=0.01)
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(96 * 5200 / 191, abs=0.05)


def test_severance_average_uses_only_months_since_hire():
    simulation = simulate(
        {
            "salaire_brut_global": {
                "2024-09": 0,
                "2024-10": 6000,
                "2024-11": 6000,
                "2024-12": 6000,
                "2025-01": 6000,
            },
            "date_embauche": {"ETERNITY": "2024-10-01"},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    assert simulation.calculate("salaire_moyen_52_semaines", "2025-01")[
        0
    ] == pytest.approx(6000, abs=0.01)


def test_severance_staff_representative_increase_art_58():
    base = {
        "salaire_brut_global": {"2025-01": 6000},
        "anciennete_annees": {"2025-01": 3},
        "licenciement_sans_faute": {"2025-01": True},
    }
    normal = simulate({**base, "representant_salaries_en_mandat": {"2025-01": False}})
    representative = simulate(
        {**base, "representant_salaries_en_mandat": {"2025-01": True}}
    )
    expected = 288 * 6000 / 191

    assert normal.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(expected, abs=0.05)
    assert representative.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(2 * expected, abs=0.05)


# --- Préavis, dommages-intérêts, art. 60 et 61 ------------------------------


@pytest.mark.parametrize(
    ("anciennete", "cadre", "mois"),
    [
        (0.5, False, 8 / 26),
        (1, False, 1),
        (5, False, 1),
        (5.01, False, 2),
        (0.5, True, 1),
        (1, True, 2),
        (5, True, 2),
        (5.01, True, 3),
    ],
)
def test_notice_indemnity_boundaries(anciennete, cadre, mois):
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": anciennete},
            "licenciement_sans_faute": {"2025-01": True},
            "preavis_respecte": {"2025-01": False},
            "salarie_cadre": {"2025-01": cadre},
        }
    )

    assert simulation.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(
        mois * 6000, abs=0.05
    )


def test_notice_indemnity_requires_unpaid_notice_and_non_fault_dismissal():
    for preavis_respecte, sans_faute, expected in [
        (True, True, 0),
        (False, False, 0),
        (False, True, 6000),
    ]:
        simulation = simulate(
            {
                "salaire_brut_global": {"2025-01": 6000},
                "anciennete_annees": {"2025-01": 3},
                "licenciement_sans_faute": {"2025-01": sans_faute},
                "preavis_respecte": {"2025-01": preavis_respecte},
            }
        )
        assert simulation.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(
            expected, abs=0.05
        )


def test_notice_indemnity_before_2005_raises():
    simulation = simulate(
        {
            "salaire_brut_global": {"2004-12": 6000},
            "anciennete_annees": {"2004-12": 3},
            "licenciement_sans_faute": {"2004-12": True},
            "preavis_respecte": {"2004-12": False},
        }
    )
    with pytest.raises(ValueError, match="only modelled from January 2005"):
        simulation.calculate("indemnite_preavis", "2004-12")


@pytest.mark.parametrize(
    ("anciennete", "mois"),
    [
        (0, 0),
        (0.1, 1.5),
        (1, 1.5),
        (1.01, 3),
        (24, 36),
        (25, 36),
        (40, 36),
    ],
)
def test_abusive_dismissal_damages_art_41(anciennete, mois):
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": anciennete},
            "licenciement_sans_faute": {"2025-01": True},
            "licenciement_abusif": {"2025-01": True},
        }
    )

    assert simulation.calculate("dommages_interets_licenciement_abusif", "2025-01")[
        0
    ] == pytest.approx(mois * 6000, abs=0.05)


def test_abusive_dismissal_damages_require_abusive_and_non_fault_dismissal():
    for abusif, sans_faute, expected in [
        (False, True, 0),
        (True, False, 0),
        (True, True, 27000),
    ]:
        simulation = simulate(
            {
                "salaire_brut_global": {"2025-01": 6000},
                "anciennete_annees": {"2025-01": 3},
                "licenciement_sans_faute": {"2025-01": sans_faute},
                "licenciement_abusif": {"2025-01": abusif},
            }
        )
        assert simulation.calculate("dommages_interets_licenciement_abusif", "2025-01")[
            0
        ] == pytest.approx(expected, abs=0.05)


def test_abusive_dismissal_alone_implies_non_fault_dismissal():
    # Article 61 excludes damages only for gross misconduct; an abusive
    # dismissal is not a gross-misconduct dismissal.
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": 3},
            "licenciement_abusif": {"2025-01": True},
            "preavis_respecte": {"2025-01": False},
        }
    )

    assert bool(simulation.calculate("licenciement_sans_faute", "2025-01")[0]) is True
    assert simulation.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(
        6000, abs=0.05
    )
    assert simulation.calculate("dommages_interets_licenciement_abusif", "2025-01")[
        0
    ] == pytest.approx(27000, abs=0.05)


def test_article_60_excludes_notice_and_damages_but_not_severance():
    common = {
        "salaire_brut_global": {"2025-01": 6000},
        "anciennete_annees": {"2025-01": 3},
        "licenciement_sans_faute": {"2025-01": True},
        "preavis_respecte": {"2025-01": False},
        "licenciement_abusif": {"2025-01": True},
    }
    retired = simulate({**common, "droit_pension_vieillesse_art526": {"2025-01": True}})

    assert bool(retired.calculate("exclusion_article_60", "2025-01")[0]) is True
    assert retired.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(0)
    assert retired.calculate("dommages_interets_licenciement_abusif", "2025-01")[
        0
    ] == pytest.approx(0)
    # Article 60 excludes only the article 59 items, not article 53 severance.
    assert retired.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(288 * 6000 / 191, abs=0.05)


def test_article_60_more_favourable_company_regime_restores_article_59_items():
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": 3},
            "licenciement_sans_faute": {"2025-01": True},
            "preavis_respecte": {"2025-01": False},
            "licenciement_abusif": {"2025-01": True},
            "droit_pension_vieillesse_art526": {"2025-01": True},
            "regime_plus_favorable_art60": {"2025-01": True},
        }
    )

    assert bool(simulation.calculate("exclusion_article_60", "2025-01")[0]) is False
    assert simulation.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(
        6000, abs=0.05
    )
    assert simulation.calculate("dommages_interets_licenciement_abusif", "2025-01")[
        0
    ] == pytest.approx(27000, abs=0.05)


def test_gross_misconduct_excludes_notice_damages_and_severance():
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 6000},
            "anciennete_annees": {"2025-01": 3},
            "licenciement_sans_faute": {"2025-01": False},
            "preavis_respecte": {"2025-01": False},
            "licenciement_abusif": {"2025-01": True},
        }
    )

    assert simulation.calculate("indemnite_preavis", "2025-01")[0] == pytest.approx(0)
    assert simulation.calculate("dommages_interets_licenciement_abusif", "2025-01")[
        0
    ] == pytest.approx(0)
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(0)


# --- Ancienneté reconstruite (arts. 351-352) -------------------------------


def test_seniority_reconstructed_from_hire_date_and_assimilated_periods():
    simulation = simulate(
        {
            "salaire_de_base": {"2025-01": 6000},
            "date_embauche": {"ETERNITY": "2020-01-01"},
            "periodes_assimilees_anciennete_annees": {"2025-01": 0.5},
        }
    )

    assert simulation.calculate("anciennete_annees", "2025-01")[0] == pytest.approx(
        5.5, abs=0.001
    )
    # 5.5 years crosses the five-year threshold: 10 % seniority bonus.
    assert simulation.calculate("prime_anciennete_legale", "2025-01")[
        0
    ] == pytest.approx(600, abs=0.01)


def test_seniority_clamped_at_zero_before_hire_date():
    simulation = simulate(
        {
            "date_embauche": {"ETERNITY": "2025-06-01"},
            "periodes_assimilees_anciennete_annees": {"2025-01": 0},
        }
    )

    assert simulation.calculate("anciennete_annees", "2025-01")[0] == pytest.approx(0)


# --- Temps partiel, SMIG/SMAG et heures supplémentaires ---------------------


def test_part_time_smig_prorating():
    for hours, salary, expected in [
        (95.5, 1633.05, True),
        (95.5, 1633.04, False),
        (100, 1710.00, True),
        (100, 1709.99, False),
        # Above the full-time reference, the minimum is capped at 191 hours.
        (300, 3266.10, True),
        (300, 3266.09, False),
    ]:
        simulation = simulate(
            {
                "salaire_brut_global": {"2025-01": salary},
                "heures_travail_mensuelles": {"2025-01": hours},
            }
        )
        assert (
            bool(simulation.calculate("salaire_conforme_smig", "2025-01")[0])
            is expected
        )


def test_part_time_smag_prorating():
    for days, salary, expected in [
        (13, 1266.72, True),
        (13, 1266.71, False),
        (30, 2533.44, True),
    ]:
        simulation = simulate(
            {
                "salaire_brut_global": {"2026-04": salary},
                "jours_travail_mensuels": {"2026-04": days},
                "secteur_agricole": {"2026-04": True},
            }
        )
        assert (
            bool(simulation.calculate("salaire_conforme_smag", "2026-04")[0])
            is expected
        )


def test_severance_minimum_is_prorated_for_part_time():
    simulation = simulate(
        {
            "salaire_brut_global": {"2025-01": 1000},
            "heures_travail_mensuelles": {"2025-01": 95.5},
            "anciennete_annees": {"2025-01": 1},
            "licenciement_sans_faute": {"2025-01": True},
        }
    )

    # Prorated SMIG floor = 17.10 × 95.5 = 1 633.05; 96 hours at 17.10.
    assert simulation.calculate("indemnite_licenciement_legale", "2025-01")[
        0
    ] == pytest.approx(96 * 17.10, abs=0.05)


def test_agricultural_overtime_uses_208_hour_month_and_bands():
    params = TBS.parameters(
        "2026-01"
    ).marche_travail.temps_travail.heures_supplementaires
    assert params.majoration_agricole_jour == pytest.approx(0.25)
    assert params.majoration_agricole_nuit == pytest.approx(0.50)
    assert params.majoration_agricole_repos_jour == pytest.approx(0.50)
    assert params.majoration_agricole_repos_nuit == pytest.approx(1.00)

    simulation = simulate(
        {
            "assiette_heures_supplementaires": {"2026-01": 5200},
            "heures_supplementaires_jour": {"2026-01": 8},
            "heures_supplementaires_nuit": {"2026-01": 4},
            "heures_supplementaires_repos_jour": {"2026-01": 2},
            "heures_supplementaires_repos_nuit": {"2026-01": 1},
            "secteur_agricole": {"2026-01": True},
        }
    )

    # 5 200 / 208 = 25 DH per hour in agriculture (art. 238).
    assert simulation.calculate("taux_horaire_heures_supplementaires", "2026-01")[
        0
    ] == pytest.approx(25, abs=0.001)
    assert simulation.calculate("majoration_heures_supplementaires", "2026-01")[
        0
    ] == pytest.approx(150, abs=0.001)
    assert simulation.calculate("remuneration_heures_supplementaires", "2026-01")[
        0
    ] == pytest.approx(15 * 25 + 150, abs=0.001)


def test_overtime_cap_enforced_on_hours_and_remuneration():
    simulation = simulate(
        {
            "assiette_heures_supplementaires": {"2026-01": 4775},
            "heures_supplementaires_jour": {"2026-01": 90},
        }
    )

    period = "2026-01"
    assert simulation.calculate("heures_supplementaires_excedees", period)[
        0
    ] == pytest.approx(10, abs=0.001)
    assert simulation.calculate("heures_supplementaires_retenues", period)[
        0
    ] == pytest.approx(80, abs=0.001)
    assert simulation.calculate("majoration_heures_supplementaires", period)[
        0
    ] == pytest.approx(80 * 25 * 0.25, abs=0.001)
    assert simulation.calculate("remuneration_heures_supplementaires", period)[
        0
    ] == pytest.approx(80 * 25 + 80 * 25 * 0.25, abs=0.001)
    assert (
        bool(simulation.calculate("heures_supplementaires_conformes", "2026")[0])
        is False
    )


def test_overtime_cap_is_shared_across_months():
    simulation = simulate(
        {
            "assiette_heures_supplementaires": {"2026-01": 4775, "2026-02": 4775},
            "heures_supplementaires_jour": {"2026-01": 60, "2026-02": 40},
            "accord_delegues_heures_supplementaires": {"2026": False},
        }
    )

    assert simulation.calculate("heures_supplementaires_retenues", "2026-01")[
        0
    ] == pytest.approx(60, abs=0.001)
    assert simulation.calculate("heures_supplementaires_retenues", "2026-02")[
        0
    ] == pytest.approx(20, abs=0.001)
    assert simulation.calculate("heures_supplementaires_excedees", "2026-02")[
        0
    ] == pytest.approx(20, abs=0.001)
    assert (
        bool(simulation.calculate("heures_supplementaires_conformes", "2026")[0])
        is False
    )


def test_overtime_before_2005_does_not_enforce_the_2005_cap():
    simulation = simulate(
        {
            "assiette_heures_supplementaires": {"2004-07": 4775},
            "heures_supplementaires_jour": {"2004-07": 90},
        }
    )

    # Décret n° 2-04-570 is modelled from 2005-01-01; July 2004 pay remains
    # computable and the annual cap is not applied retroactively.
    assert simulation.calculate("heures_supplementaires_excedees", "2004-07")[
        0
    ] == pytest.approx(0, abs=0.001)
    assert simulation.calculate("heures_supplementaires_retenues", "2004-07")[
        0
    ] == pytest.approx(90, abs=0.001)
    assert simulation.calculate("remuneration_heures_supplementaires", "2004-07")[
        0
    ] == pytest.approx(90 * 25 * 1.25, abs=0.01)
    assert (
        bool(simulation.calculate("heures_supplementaires_conformes", "2004")[0])
        is True
    )
    assert simulation.calculate("heures_supplementaires_annuelles", "2004")[
        0
    ] == pytest.approx(90, abs=0.001)


def test_overtime_negative_hours_are_clamped():
    simulation = simulate(
        {
            "assiette_heures_supplementaires": {"2026-01": 4775},
            "heures_supplementaires_jour": {"2026-01": -5},
            "heures_supplementaires_nuit": {"2026-01": 4},
        }
    )

    assert simulation.calculate("heures_supplementaires_mensuelles", "2026-01")[
        0
    ] == pytest.approx(4, abs=0.001)
    assert simulation.calculate("remuneration_heures_supplementaires", "2026-01")[
        0
    ] == pytest.approx(4 * 25 + 4 * 25 * 0.5, abs=0.001)


def test_code_travail_outputs_are_vectorised():
    simulation = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "constant": {
                    "salaire_brut_global": {
                        **{f"2024-{m:02d}": 6000 for m in range(1, 13)},
                        "2025-01": 6000,
                    },
                    "anciennete_annees": {"2025-01": 1},
                    "licenciement_sans_faute": {"2025-01": True},
                },
                "variable": {
                    "salaire_brut_global": {
                        **{
                            f"2024-{m:02d}": 12000 if m == 6 else 6000
                            for m in range(1, 13)
                        },
                        "2025-01": 6000,
                    },
                    "anciennete_annees": {"2025-01": 1},
                    "licenciement_sans_faute": {"2025-01": True},
                },
                "idle": {},
            }
        },
    )

    average = simulation.calculate("salaire_moyen_52_semaines", "2025-01")
    assert average == pytest.approx([6000, 6500, 0], abs=0.01)
    severance = simulation.calculate("indemnite_licenciement_legale", "2025-01")
    assert severance == pytest.approx([96 * 6000 / 191, 96 * 6500 / 191, 0], abs=0.05)


# --- Congé annuel payé : jours pris, indemnité et solde --------------------


def test_paid_leave_taken_indemnity_and_remaining_balance():
    simulation = simulate(
        {
            "salaire_brut_global": {"2026-01": 6000, "2026-02": 6000},
            "indemnite_frais_professionnels": {"2026-01": 300, "2026-02": 0},
            "anciennete_annees": {"2026-01": 3, "2026-02": 3},
            "jours_conges_pris": {"2026-01": 6, "2026-02": 4},
        }
    )

    # 18 days acquired after six months of service (3 years).
    assert simulation.calculate("conges_jours_acquis", "2026")[0] == pytest.approx(
        18, abs=0.001
    )
    assert simulation.calculate("jours_conges_pris_annee", "2026")[0] == pytest.approx(
        10, abs=0.001
    )
    assert simulation.calculate("conges_jours_restants", "2026")[0] == pytest.approx(
        8, abs=0.001
    )
    # Article 250: benefits in kind are included, expense reimbursements are not.
    assert simulation.calculate("assiette_indemnite_conges_payes", "2026-01")[
        0
    ] == pytest.approx(5700, abs=0.01)
    assert simulation.calculate("indemnite_conges_payes", "2026-02")[
        0
    ] == pytest.approx(4 * 6000 / 26, abs=0.05)


def test_paid_leave_end_of_contract_balance():
    simulation = simulate(
        {
            "salaire_brut_global": {"2026-12": 6000},
            "date_embauche": {"ETERNITY": "2023-01-01"},
            "jours_conges_pris": {"2026-01": 6},
            "fin_contrat": {"2026-12": True},
        }
    )

    assert simulation.calculate("indemnite_conges_payes_solde_contrat", "2026-12")[
        0
    ] == pytest.approx(12 * 6000 / 26, abs=0.05)


def test_paid_leave_end_of_contract_prorates_current_year():
    simulation = simulate(
        {
            "salaire_brut_global": {"2026-06": 6000},
            "date_embauche": {"ETERNITY": "2023-01-01"},
            "fin_contrat": {"2026-06": True},
        }
    )

    # Six months into the leave year: 18 × 6 / 12 = 9 days.
    assert simulation.calculate("indemnite_conges_payes_solde_contrat", "2026-06")[
        0
    ] == pytest.approx(9 * 6000 / 26, abs=0.05)


def test_paid_leave_end_of_contract_short_service_art_251_252():
    # Hired 15 November 2025: November counts as a full month, so 3 months of
    # service at 1.5 days = 4.5 days (article 251 start-month fraction rule).
    simulation = simulate(
        {
            "salaire_brut_global": {"2026-01": 6000},
            "date_embauche": {"ETERNITY": "2025-11-15"},
            "fin_contrat": {"2026-01": True},
        }
    )

    assert simulation.calculate("indemnite_conges_payes_solde_contrat", "2026-01")[
        0
    ] == pytest.approx(4.5 * 6000 / 26, abs=0.05)


def test_paid_leave_solde_requires_one_month_and_fin_de_contrat():
    for fin_contrat, date_embauche, expected in [
        (False, "2023-01-01", 0),
        (True, None, 0),
        (True, "2023-01-01", 18 * 6000 / 26),
    ]:
        inputs = {
            "salaire_brut_global": {"2026-12": 6000},
            "fin_contrat": {"2026-12": fin_contrat},
        }
        if date_embauche is not None:
            inputs["date_embauche"] = {"ETERNITY": date_embauche}
        simulation = simulate(inputs)
        assert simulation.calculate("indemnite_conges_payes_solde_contrat", "2026-12")[
            0
        ] == pytest.approx(expected, abs=0.05)
