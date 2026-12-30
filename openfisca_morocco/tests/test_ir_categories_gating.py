"""Dated gates, historical boundaries and edge cases for non-salarial IR.

The rental, capital and foreign-income rules are encoded from their first
verified statutory dates: rental net income and capital income from 2007,
non-listed securities gains from 2010, foreign income, foreign capital income
and foreign capital profits from 2008, property gains and article 28
deductions from 2007, rental withholding and the liberatory rental option
from 2025, and the unified professional regimes from 2022. A non-zero input
before the encoded start must raise rather than be silently ignored.
"""

import numpy as np
import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def simulate(period, **person_inputs):
    situation = {
        "persons": {"contribuable": person_inputs},
        "households": {"menage": {"adults": ["contribuable"]}},
    }
    builder = SimulationBuilder()
    builder.set_default_period(str(period))
    return builder.build_from_dict(SYSTEM, situation)


def calculate(period, variable, **person_inputs):
    simulation = simulate(period, **person_inputs)
    return simulation.calculate(variable, str(period))


def calculate_scalar(period, variable, **person_inputs):
    return float(calculate(period, variable, **person_inputs)[0])


# ---------------------------------------------------------------------------
# Pre-2007 / pre-2025 gates
# ---------------------------------------------------------------------------


def test_rental_income_before_2007_raises():
    simulation = simulate("2006", revenus_fonciers_bruts=100_000)
    with pytest.raises(ValueError, match="Rental income.*2007"):
        simulation.calculate("revenu_foncier_net", "2006")
    # The global-income pipeline also fails on 2006, through its salary
    # sub-pipeline before it reaches the rental category.
    with pytest.raises(ValueError, match="IR pipeline.*2007"):
        simulation.calculate("revenu_global_imposable", "2006")


def test_rental_net_income_applies_from_2007_through_2024_without_withholding():
    for year in ("2007", "2014", "2024"):
        simulation = simulate(year, revenus_fonciers_bruts=100_000)
        assert simulation.calculate("revenu_foncier_net", year)[0] == pytest.approx(
            60_000
        )
        assert simulation.calculate("revenu_global_imposable", year)[
            0
        ] == pytest.approx(60_000)
        # The withholding threshold is only modelled from 2025, so the
        # withholding and the final IR raise on non-zero pre-2025 rents even
        # though the net rental base itself computes.
        with pytest.raises(ValueError, match="Rental withholding.*2025"):
            simulation.calculate("retenue_fonciere", year)
        with pytest.raises(ValueError, match="Rental withholding.*2025"):
            simulation.calculate("impot_sur_le_revenu", year)
        zero = simulate(year)
        assert zero.calculate("retenue_fonciere", year)[0] == 0
        assert zero.calculate("impot_sur_le_revenu", year)[0] == 0


def test_negative_rental_income_is_clamped_from_2007():
    simulation = simulate("2007", revenus_fonciers_bruts=-5_000)
    assert simulation.calculate("revenu_foncier_net", "2007")[0] == 0
    assert simulation.calculate("revenu_global_imposable", "2007")[0] == 0


def test_rental_withholding_before_2025_raises_even_for_negative_input():
    for amount in (10_000, -5_000):
        simulation = simulate("2024", revenus_fonciers_bruts=amount)
        with pytest.raises(ValueError, match="Rental withholding.*2025"):
            simulation.calculate("retenue_fonciere", "2024")


def test_rental_withholding_boundaries_in_2025_and_2026():
    cases_2025_2026 = (
        (-5_000, 0),
        (0, 0),
        (40_000, 0),
        (40_001, 4_000.1),
        (119_999, 11_999.9),
        (120_000, 18_000),
        (150_000, 22_500),
    )
    for year in ("2025", "2026"):
        for rent, expected in cases_2025_2026:
            assert calculate_scalar(
                year, "retenue_fonciere", revenus_fonciers_bruts=rent
            ) == pytest.approx(expected)
    cases_2027 = (
        (-5_000, 0),
        (0, 0),
        (60_000, 0),
        (60_001, 6_000.1),
        (119_999, 11_999.9),
        (120_000, 18_000),
        (150_000, 22_500),
    )
    for rent, expected in cases_2027:
        assert calculate_scalar(
            "2027", "retenue_fonciere", revenus_fonciers_bruts=rent
        ) == pytest.approx(expected)


def test_liberatory_rental_option_guard_and_computation():
    for year in ("2007", "2024"):
        for inputs in (
            {"revenus_fonciers_bruts": 100_000},
            {"option_foncier_liberatoire": True},
        ):
            simulation = simulate(year, **inputs)
            with pytest.raises(ValueError, match="liberatory rental option.*2025"):
                simulation.calculate("impot_foncier_liberatoire", year)
        zero = simulate(year)
        assert zero.calculate("impot_foncier_liberatoire", year)[0] == 0

    simulation = simulate(
        "2025",
        revenus_fonciers_bruts=100_000,
        option_foncier_liberatoire=True,
    )
    assert simulation.calculate("impot_foncier_liberatoire", "2025")[
        0
    ] == pytest.approx(20_000)
    assert simulation.calculate("revenu_global_imposable", "2025")[0] == 0
    assert simulation.calculate("impot_sur_le_revenu_menage", "2025")[
        0
    ] == pytest.approx(20_000)

    no_option = simulate("2025", revenus_fonciers_bruts=100_000)
    assert no_option.calculate("impot_foncier_liberatoire", "2025")[0] == 0
    assert no_option.calculate("retenue_fonciere", "2025")[0] == pytest.approx(10_000)

    negative_option = simulate(
        "2025",
        revenus_fonciers_bruts=-5_000,
        option_foncier_liberatoire=True,
    )
    assert negative_option.calculate("impot_foncier_liberatoire", "2025")[0] == 0


def test_capital_income_before_2007_raises():
    for variable, inputs in (
        ("impot_dividendes", {"dividendes_bruts": 10_000}),
        ("impot_interets", {"interets_bruts": 10_000}),
        ("impot_plus_values", {"plus_values_actions_cotees": 10_000}),
        ("impot_plus_values", {"plus_values_titres_non_cotes": 10_000}),
        ("impot_capitaux_mobiliers", {"dividendes_bruts": -5_000}),
    ):
        simulation = simulate("2006", **inputs)
        with pytest.raises(ValueError, match="Capital income.*2007"):
            simulation.calculate(variable, "2006")
    zero = simulate("2006")
    assert zero.calculate("impot_capitaux_mobiliers", "2006")[0] == 0


def test_capital_income_rates_across_dated_transitions():
    # Dividends: 10 % (2007-2012), 15 % (2013-2024), 12.5 % (2025),
    # 11.25 % (2026), 10 % (2027).
    for year, rate in (
        ("2007", 0.10),
        ("2012", 0.10),
        ("2013", 0.15),
        ("2024", 0.15),
        ("2025", 0.125),
        ("2026", 0.1125),
        ("2027", 0.10),
    ):
        simulation = simulate(year, dividendes_bruts=100_000)
        assert simulation.calculate("impot_dividendes", year)[0] == pytest.approx(
            100_000 * rate
        )

    for year in ("2007", "2012", "2013", "2024", "2025", "2026", "2027"):
        simulation = simulate(year, interets_bruts=100_000)
        assert simulation.calculate("impot_interets", year)[0] == pytest.approx(30_000)

    # Listed securities gains: 10 % in 2007, 15 % from 2008.
    for year, rate in (
        ("2007", 0.10),
        ("2008", 0.15),
        ("2012", 0.15),
        ("2025", 0.15),
        ("2026", 0.15),
    ):
        simulation = simulate(year, plus_values_actions_cotees=100_000)
        assert simulation.calculate("impot_plus_values", year)[0] == pytest.approx(
            100_000 * rate
        )

    simulation = simulate(
        "2010",
        dividendes_bruts=100_000,
        interets_bruts=100_000,
        plus_values_actions_cotees=100_000,
        plus_values_titres_non_cotes=100_000,
    )
    assert simulation.calculate("impot_capitaux_mobiliers", "2010")[0] == pytest.approx(
        100_000 * (0.10 + 0.30 + 0.15 + 0.20)
    )


def test_non_listed_securities_gains_start_in_2010():
    for year in ("2007", "2008", "2009"):
        for amount in (10_000, -5_000):
            simulation = simulate(year, plus_values_titres_non_cotes=amount)
            with pytest.raises(ValueError, match="Non-listed securities gains.*2010"):
                simulation.calculate("impot_plus_values", year)
        offsetting = simulate(
            year,
            plus_values_actions_cotees=10_000,
            plus_values_titres_non_cotes=-10_000,
        )
        with pytest.raises(ValueError, match="Non-listed securities gains.*2010"):
            offsetting.calculate("impot_plus_values", year)
        # Listed gains alone work from 2007.
        listed = simulate(year, plus_values_actions_cotees=100_000)
        expected_rate = 0.10 if year == "2007" else 0.15
        assert listed.calculate("impot_plus_values", year)[0] == pytest.approx(
            100_000 * expected_rate
        )

    for year in ("2010", "2011", "2024", "2026"):
        simulation = simulate(year, plus_values_titres_non_cotes=100_000)
        assert simulation.calculate("impot_plus_values", year)[0] == pytest.approx(
            20_000
        )


def test_negative_capital_inputs_are_clamped_from_2007():
    simulation = simulate(
        "2007",
        dividendes_bruts=-10_000,
        interets_bruts=-10_000,
        plus_values_actions_cotees=-10_000,
    )
    for variable in (
        "impot_dividendes",
        "impot_interets",
        "impot_plus_values",
        "impot_capitaux_mobiliers",
    ):
        assert simulation.calculate(variable, "2007")[0] == 0

    simulation = simulate(
        "2026",
        dividendes_bruts=-10_000,
        interets_bruts=-10_000,
        plus_values_titres_non_cotes=-10_000,
    )
    assert simulation.calculate("impot_capitaux_mobiliers", "2026")[0] == 0


def test_offsetting_capital_inputs_do_not_slip_past_pre_2007_gate():
    for inputs in (
        {"dividendes_bruts": 10_000, "interets_bruts": -10_000},
        {"plus_values_actions_cotees": 10_000, "plus_values_titres_non_cotes": -10_000},
    ):
        simulation = simulate("2006", **inputs)
        with pytest.raises(ValueError, match="Capital income.*2007"):
            simulation.calculate("impot_capitaux_mobiliers", "2006")


# ---------------------------------------------------------------------------
# Foreign income
# ---------------------------------------------------------------------------


def test_foreign_income_before_2008_raises():
    for amount in (100_000, -5_000):
        simulation = simulate("2007", revenus_etrangers_bruts=amount)
        with pytest.raises(ValueError, match="Foreign income.*2008"):
            simulation.calculate("revenu_etranger_imposable", "2007")
        with pytest.raises(ValueError, match="Foreign income.*2008"):
            simulation.calculate("revenu_global_imposable", "2007")
        with pytest.raises(ValueError, match="Foreign income.*2008"):
            simulation.calculate("impot_sur_le_revenu", "2007")
    zero = simulate("2007")
    assert zero.calculate("revenu_etranger_imposable", "2007")[0] == 0


def test_foreign_income_applies_from_2008():
    simulation = simulate("2008", revenus_etrangers_bruts=100_000)
    assert simulation.calculate("revenu_etranger_imposable", "2008")[
        0
    ] == pytest.approx(100_000)
    # 2008 barème on 100 000 DH: 6 000 × 15 % + 15 000 × 25 %
    # + 15 000 × 35 % + 40 000 × 40 % = 25 900 DH.
    assert simulation.calculate("impot_sur_le_revenu", "2008")[0] == pytest.approx(
        25_900
    )

    mixed = simulate(
        "2008",
        revenu_professionnel_net=100_000,
        revenus_etrangers_bruts=50_000,
    )
    assert mixed.calculate("revenu_global_imposable", "2008")[0] == pytest.approx(
        150_000
    )
    # 2008 barème on 150 000 DH: 6 000 × 15 % + 15 000 × 25 %
    # + 15 000 × 35 % + 60 000 × 40 % + 30 000 × 42 % = 46 500 DH.
    assert mixed.calculate("impot_sur_le_revenu", "2008")[0] == pytest.approx(46_500)

    negative = simulate("2008", revenus_etrangers_bruts=-5_000)
    assert negative.calculate("revenu_etranger_imposable", "2008")[0] == 0
    assert negative.calculate("impot_sur_le_revenu", "2008")[0] == 0


def test_foreign_income_applies_in_2026_and_2027():
    # IR on 100 000 DH: 2026 barème (art. 73-I LF 50-25) 2 000 + 4 000 + 6 000
    # = 12 000; 2027 transitional barème (art. 247-XXXXVII, LF 60-26)
    # 10 % × 20 000 + 20 % × 20 000 = 6 000, with the 60 000 DH zero bracket.
    for year, impot in (("2026", 12_000), ("2027", 6_000)):
        simulation = simulate(year, revenus_etrangers_bruts=100_000)
        assert simulation.calculate("revenu_etranger_imposable", year)[
            0
        ] == pytest.approx(100_000)
        assert simulation.calculate("impot_sur_le_revenu", year)[0] == pytest.approx(
            impot
        )


def test_negative_foreign_income_is_clamped_in_2026():
    simulation = simulate("2026", revenus_etrangers_bruts=-5_000)
    assert simulation.calculate("revenu_etranger_imposable", "2026")[0] == 0
    assert simulation.calculate("impot_sur_le_revenu", "2026")[0] == 0


def test_foreign_income_gate_is_vectorized_over_all_persons():
    situation = {
        "persons": {
            "salary_only": {},
            "foreign_income": {"revenus_etrangers_bruts": {"2007": 100_000}},
        },
        "households": {"menage": {"adults": ["salary_only", "foreign_income"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Foreign income.*2008"):
        simulation.calculate("impot_sur_le_revenu", "2007")


# ---------------------------------------------------------------------------
# Foreign capital income and profits
# ---------------------------------------------------------------------------


def test_foreign_capital_income_before_2008_raises():
    for variable in (
        "revenus_capitaux_etrangers_bruts",
        "profits_capitaux_etrangers",
    ):
        for amount in (10_000, -5_000):
            simulation = simulate("2007", **{variable: amount})
            with pytest.raises(ValueError, match="Foreign capital income.*2008"):
                simulation.calculate("impot_capitaux_etrangers", "2007")
    zero = simulate("2007")
    assert zero.calculate("impot_capitaux_etrangers", "2007")[0] == 0


def test_foreign_capital_income_and_profits_from_2008():
    # 2008-2010: art. 73-II-G-6° taxes foreign capital income at 30 %,
    # art. 73-II-F-5° taxes foreign capital profits at 20 %.
    for year in ("2008", "2010"):
        simulation = simulate(
            year,
            revenus_capitaux_etrangers_bruts=100_000,
            profits_capitaux_etrangers=100_000,
        )
        assert simulation.calculate("impot_capitaux_etrangers", year)[
            0
        ] == pytest.approx(100_000 * 0.30 + 100_000 * 0.20)
        negative = simulate(
            year,
            revenus_capitaux_etrangers_bruts=-5_000,
            profits_capitaux_etrangers=-5_000,
        )
        assert negative.calculate("impot_capitaux_etrangers", year)[0] == 0

    # From 1 January 2011 the foreign capital income rate drops to 15 %
    # (LF 43-10 art. 73-II-C-2° and art. 7); profits stay at 20 %.
    for year in ("2011", "2012", "2025", "2026"):
        simulation = simulate(
            year,
            revenus_capitaux_etrangers_bruts=100_000,
            profits_capitaux_etrangers=100_000,
        )
        assert simulation.calculate("impot_capitaux_etrangers", year)[
            0
        ] == pytest.approx(100_000 * 0.15 + 100_000 * 0.20)
        negative = simulate(
            year,
            revenus_capitaux_etrangers_bruts=-5_000,
            profits_capitaux_etrangers=-5_000,
        )
        assert negative.calculate("impot_capitaux_etrangers", year)[0] == 0


def test_foreign_capital_offsetting_inputs_raise_before_2008():
    simulation = simulate(
        "2007",
        revenus_capitaux_etrangers_bruts=10_000,
        profits_capitaux_etrangers=-10_000,
    )
    with pytest.raises(ValueError, match="Foreign capital income.*2008"):
        simulation.calculate("impot_capitaux_etrangers", "2007")


def test_foreign_capital_gate_is_vectorized_over_all_persons():
    situation = {
        "persons": {
            "clean": {},
            "foreign_capital": {"revenus_capitaux_etrangers_bruts": {"2007": 10_000}},
        },
        "households": {"menage": {"adults": ["clean", "foreign_capital"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Foreign capital income.*2008"):
        simulation.calculate("impot_capitaux_etrangers", "2007")


# ---------------------------------------------------------------------------
# Article 28 deductions
# ---------------------------------------------------------------------------


def test_article28_deduction_before_2007_raises():
    for variable in (
        "dons_organismes",
        "interets_pret_logement",
        "primes_assurance_retraite",
    ):
        for amount in (10_000, -5_000):
            simulation = simulate("2006", **{variable: amount})
            with pytest.raises(ValueError, match="Article 28.*2007"):
                simulation.calculate("deductions_revenu_global", "2006")
    offsetting = simulate(
        "2006",
        dons_organismes=10_000,
        interets_pret_logement=-10_000,
    )
    with pytest.raises(ValueError, match="Article 28.*2007"):
        offsetting.calculate("deductions_revenu_global", "2006")
    zero = simulate("2006")
    assert zero.calculate("deductions_revenu_global", "2006")[0] == 0


def test_article28_historical_caps_and_ceilings():
    # Housing loan interest: 10 % of global income from 2007.
    for year in ("2007", "2014", "2015"):
        simulation = simulate(
            year,
            revenu_professionnel_net=100_000,
            interets_pret_logement=50_000,
        )
        assert simulation.calculate("deductions_revenu_global", year)[
            0
        ] == pytest.approx(10_000)
        exact = simulate(
            year,
            revenu_professionnel_net=100_000,
            interets_pret_logement=10_000,
        )
        assert exact.calculate("deductions_revenu_global", year)[0] == pytest.approx(
            10_000
        )

    # Retirement premiums: 6 % through 2014, 10 % from 2015.
    for year in ("2007", "2014"):
        simulation = simulate(
            year,
            revenu_professionnel_net=100_000,
            primes_assurance_retraite=20_000,
        )
        assert simulation.calculate("deductions_revenu_global", year)[
            0
        ] == pytest.approx(6_000)
        exact = simulate(
            year,
            revenu_professionnel_net=100_000,
            primes_assurance_retraite=6_000,
        )
        assert exact.calculate("deductions_revenu_global", year)[0] == pytest.approx(
            6_000
        )
    for year in ("2015", "2024", "2025", "2026", "2027"):
        simulation = simulate(
            year,
            revenu_professionnel_net=100_000,
            primes_assurance_retraite=20_000,
        )
        assert simulation.calculate("deductions_revenu_global", year)[
            0
        ] == pytest.approx(10_000)
        exact = simulate(
            year,
            revenu_professionnel_net=100_000,
            primes_assurance_retraite=10_000,
        )
        assert exact.calculate("deductions_revenu_global", year)[0] == pytest.approx(
            10_000
        )

    # Donations are not capped, from 2007.
    donations = simulate(
        "2007",
        revenu_professionnel_net=100_000,
        dons_organismes=50_000,
    )
    assert donations.calculate("deductions_revenu_global", "2007")[0] == pytest.approx(
        50_000
    )


def test_article28_salary_only_and_mixed_income_caps():
    # Salary-only: full net salary cap through 2014, 50 % from 2015.
    # 2007 net salary = 100 000 − 17 % frais = 83 000;
    # 2014 net salary = 100 000 − 20 % frais = 80 000;
    # 2015 net salary = 80 000, 50 % = 40 000.
    assert calculate_scalar(
        "2007",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        primes_assurance_retraite=100_000,
    ) == pytest.approx(83_000)
    assert calculate_scalar(
        "2014",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        primes_assurance_retraite=100_000,
    ) == pytest.approx(80_000)
    assert calculate_scalar(
        "2015",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        primes_assurance_retraite=100_000,
    ) == pytest.approx(40_000)

    # Mixed income: the model keeps the more favourable cap.
    # 2007: global income = 83 000 + 60 000 = 143 000, 6 % = 8 580;
    # salary cap 83 000 wins.
    assert calculate_scalar(
        "2007",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        revenus_fonciers_bruts=100_000,
        primes_assurance_retraite=100_000,
    ) == pytest.approx(83_000)
    # 2015: global income = 80 000 + 60 000 = 140 000, 10 % = 14 000;
    # salary cap 40 000 wins.
    assert calculate_scalar(
        "2015",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        revenus_fonciers_bruts=100_000,
        primes_assurance_retraite=100_000,
    ) == pytest.approx(40_000)
    # 2015 mixed income where the global cap wins over the salary cap.
    assert calculate_scalar(
        "2015",
        "deductions_revenu_global",
        salaire_brut_global=100_000,
        revenu_professionnel_net=1_000_000,
        primes_assurance_retraite=200_000,
    ) == pytest.approx(108_000)


def test_article28_negative_inputs_are_clamped():
    simulation = simulate(
        "2007",
        revenu_professionnel_net=100_000,
        interets_pret_logement=-5_000,
        primes_assurance_retraite=-5_000,
        dons_organismes=-5_000,
    )
    assert simulation.calculate("deductions_revenu_global", "2007")[0] == 0
    offsetting = simulate(
        "2007",
        dons_organismes=10_000,
        interets_pret_logement=-10_000,
    )
    assert offsetting.calculate("deductions_revenu_global", "2007")[0] == pytest.approx(
        10_000
    )


def test_article28_gate_is_vectorized_over_all_persons():
    situation = {
        "persons": {
            "clean": {},
            "deduction": {"dons_organismes": {"2006": 10_000}},
        },
        "households": {"menage": {"adults": ["clean", "deduction"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Article 28.*2007"):
        simulation.calculate("deductions_revenu_global", "2006")


# ---------------------------------------------------------------------------
# Property gains
# ---------------------------------------------------------------------------


def test_property_gain_before_2007_raises():
    for inputs in (
        {"prix_cession_immobilier": 1_000_000},
        {"prix_cession_immobilier": -1_000_000},
        {"prix_acquisition_immobilier": 500_000},
        {"frais_cession_immobilier": 10_000},
        {"depenses_investissement_immobilier": 10_000},
        {"total_cessions_immobilieres_annee": 500_000},
        {"habitation_principale_cedee": True},
        {"annees_detention_habitation": 10},
    ):
        simulation = simulate("2006", **inputs)
        with pytest.raises(ValueError, match="Property gains.*2007"):
            simulation.calculate("plus_value_immobiliere_imposable", "2006")
        with pytest.raises(ValueError, match="Property gains.*2007"):
            simulation.calculate("impot_plus_value_immobiliere", "2006")
    zero = simulate("2006")
    assert zero.calculate("plus_value_immobiliere_imposable", "2006")[0] == 0
    assert zero.calculate("impot_plus_value_immobiliere", "2006")[0] == 0


def test_property_gain_annual_threshold_history():
    # 2007-2011: 60 000 DH annual threshold; 2012 annual period resolves the
    # pre-17-May threshold (60 000), while the parameter changes on 2012-05-17.
    for year in ("2007", "2011", "2012"):
        exempt = simulate(
            year,
            prix_cession_immobilier=100_000,
            prix_acquisition_immobilier=50_000,
            total_cessions_immobilieres_annee=60_000,
        )
        assert exempt.calculate("plus_value_immobiliere_imposable", year)[0] == 0
        taxable = simulate(
            year,
            prix_cession_immobilier=100_000,
            prix_acquisition_immobilier=50_000,
            total_cessions_immobilieres_annee=60_001,
        )
        # Base = 100 000 − 50 000 × 1.15 = 42 500; tax at 20 % = 8 500.
        assert taxable.calculate("plus_value_immobiliere_imposable", year)[
            0
        ] == pytest.approx(42_500)
        assert taxable.calculate("impot_plus_value_immobiliere", year)[
            0
        ] == pytest.approx(8_500)

    assert (
        SYSTEM.parameters(
            "2012-05-16"
        ).impot_revenu.revenus_categoriels.patrimoine.seuil_exoneration_cessions
        == pytest.approx(60_000)
    )
    assert (
        SYSTEM.parameters(
            "2012-05-17"
        ).impot_revenu.revenus_categoriels.patrimoine.seuil_exoneration_cessions
        == pytest.approx(140_000)
    )

    for year in ("2013", "2018", "2025", "2026"):
        exempt = simulate(
            year,
            prix_cession_immobilier=100_000,
            prix_acquisition_immobilier=50_000,
            total_cessions_immobilieres_annee=140_000,
        )
        assert exempt.calculate("plus_value_immobiliere_imposable", year)[0] == 0
        taxable = simulate(
            year,
            prix_cession_immobilier=100_000,
            prix_acquisition_immobilier=50_000,
            total_cessions_immobilieres_annee=140_001,
        )
        assert taxable.calculate("plus_value_immobiliere_imposable", year)[
            0
        ] == pytest.approx(42_500)
        assert taxable.calculate("impot_plus_value_immobiliere", year)[
            0
        ] == pytest.approx(8_500)


def test_property_gain_main_residence_duration_history():
    # 8 years through 2022, 5 years from 2023.
    for year in ("2007", "2014", "2022"):
        taxed_7 = simulate(
            year,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=7,
        )
        assert taxed_7.calculate("plus_value_immobiliere_imposable", year)[
            0
        ] == pytest.approx(540_000)
        assert taxed_7.calculate("impot_plus_value_immobiliere", year)[
            0
        ] == pytest.approx(108_000)
        exempt_8 = simulate(
            year,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=8,
        )
        assert exempt_8.calculate("plus_value_immobiliere_imposable", year)[0] == 0

    for year in ("2023", "2024", "2025", "2026"):
        taxed_4 = simulate(
            year,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=4,
        )
        assert taxed_4.calculate("plus_value_immobiliere_imposable", year)[
            0
        ] == pytest.approx(540_000)
        exempt_5 = simulate(
            year,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=5,
        )
        assert exempt_5.calculate("plus_value_immobiliere_imposable", year)[0] == 0


def test_property_gain_negative_inputs_are_clamped_from_2007():
    simulation = simulate(
        "2007",
        prix_cession_immobilier=-1_000_000,
        prix_acquisition_immobilier=-1_000_000,
        frais_cession_immobilier=-10_000,
        depenses_investissement_immobilier=-10_000,
    )
    assert simulation.calculate("plus_value_immobiliere_imposable", "2007")[0] == 0
    assert simulation.calculate("impot_plus_value_immobiliere", "2007")[0] == 0


def test_property_gain_gate_is_vectorized_over_all_persons():
    situation = {
        "persons": {
            "clean": {},
            "property": {
                "prix_cession_immobilier": {"2006": 1_000_000},
            },
        },
        "households": {"menage": {"adults": ["clean", "property"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Property gains.*2007"):
        simulation.calculate("plus_value_immobiliere_imposable", "2006")


# ---------------------------------------------------------------------------
# Professional income and regimes
# ---------------------------------------------------------------------------


def test_professional_income_applies_from_2007():
    # 100 000 DH at the 2007 scale: 6 000 × 15 % + 15 000 × 25 %
    # + 15 000 × 35 % + 40 000 × 40 % = 25 900 DH.
    assert calculate_scalar(
        "2007", "impot_sur_le_revenu", revenu_professionnel_net=100_000
    ) == pytest.approx(25_900)
    assert calculate_scalar(
        "2025", "impot_sur_le_revenu", revenu_professionnel_net=100_000
    ) == pytest.approx(12_000)


def test_professional_regimes_pre_2022_raise_and_2022_apply():
    for year in ("2007", "2014", "2021"):
        for regime, variable in (
            ("cpu", "impot_contribution_professionnelle_unique"),
            ("auto_entrepreneur", "impot_auto_entrepreneur"),
            ("net_simplifie", "revenu_professionnel_imposable"),
        ):
            simulation = simulate(year, regime_professionnel=regime)
            with pytest.raises(
                ValueError,
                match="(Professional regimes|simplified, CPU).*2022",
            ):
                simulation.calculate(variable, year)
        turnover = simulate(year, chiffre_affaires_professionnel=100_000)
        with pytest.raises(ValueError, match="Professional regimes.*2022"):
            turnover.calculate("impot_contribution_professionnelle_unique", year)
        zero = simulate(year)
        assert zero.calculate("impot_contribution_professionnelle_unique", year)[0] == 0
        assert zero.calculate("impot_auto_entrepreneur", year)[0] == 0

    # Auto-entrepreneur in 2022 (0.5 % commercial = 1 000 DH + 1 560 DH
    # droits complémentaires).
    sim_ae = simulate(
        "2022",
        regime_professionnel="auto_entrepreneur",
        nature_activite_professionnelle="commercial",
        chiffre_affaires_professionnel=200_000,
    )
    assert sim_ae.calculate("impot_auto_entrepreneur", "2022")[0] == pytest.approx(
        2_560
    )

    # CPU in 2022 (alimentation_generale coeff 0.06, 10 % -> 1 200 droits
    # + 2 280 complément).
    sim_cpu = simulate(
        "2022",
        regime_professionnel="cpu",
        categorie_professionnelle="alimentation_generale",
        chiffre_affaires_professionnel=200_000,
    )
    assert sim_cpu.calculate("impot_contribution_professionnelle_unique", "2022")[
        0
    ] == pytest.approx(3_480)

    # Parameter-tree historical values remain documented.
    ae_2014 = SYSTEM.parameters(
        "2014-01-01"
    ).impot_revenu.regimes_professionnels.auto_entrepreneur
    ae_2019 = SYSTEM.parameters(
        "2019-01-01"
    ).impot_revenu.regimes_professionnels.auto_entrepreneur
    assert ae_2014.taux_commercial == pytest.approx(0.01)
    assert ae_2014.taux_services == pytest.approx(0.02)
    assert ae_2019.taux_commercial == pytest.approx(0.005)
    assert ae_2019.taux_services == pytest.approx(0.01)


# ---------------------------------------------------------------------------
# Vectorization, multi-person households and zero-input invariants
# ---------------------------------------------------------------------------


def test_historical_categories_are_vectorized_over_500_entities():
    situations = (
        ("2007", "revenu_foncier_net", "revenus_fonciers_bruts", 100_000, 60_000),
        ("2007", "impot_capitaux_mobiliers", "dividendes_bruts", 10_000, 1_000),
        (
            "2010",
            "impot_plus_values",
            "plus_values_titres_non_cotes",
            10_000,
            2_000,
        ),
        (
            "2011",
            "impot_capitaux_etrangers",
            "revenus_capitaux_etrangers_bruts",
            10_000,
            1_500,
        ),
        ("2025", "retenue_fonciere", "revenus_fonciers_bruts", 100_000, 10_000),
    )
    for year, variable, input_name, amount, expected in situations:
        persons = {
            f"p{i}": {input_name: {year: amount if i % 2 == 0 else 0}}
            for i in range(500)
        }
        households = {f"h{i}": {"adults": [f"p{i}"]} for i in range(500)}
        simulation = SimulationBuilder().build_from_dict(
            SYSTEM, {"persons": persons, "households": households}
        )
        values = simulation.calculate(variable, year)
        assert len(values) == 500
        assert values.tolist() == [
            float(expected) if i % 2 == 0 else 0.0 for i in range(500)
        ]


def test_multi_person_household_aggregates_dated_categories_2025():
    situation = {
        "persons": {
            "p1": {
                "revenu_professionnel_net": {"2025": 100_000},
                "revenus_fonciers_bruts": {"2025": 100_000},
                "dividendes_bruts": {"2025": 10_000},
            },
            "p2": {
                "revenus_fonciers_bruts": {"2025": 30_000},
                "profits_capitaux_etrangers": {"2025": 10_000},
                "prix_cession_immobilier": {"2025": 500_000},
                "prix_acquisition_immobilier": {"2025": 400_000},
            },
        },
        "households": {"menage": {"adults": ["p1", "p2"]}},
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)

    # p1: global income = 100 000 professional + 60 000 net rent = 160 000;
    # 2025 IR = 32 400, less 10 000 rental withholding = 22 400 due;
    # dividends 10 000 × 12.5 % = 1 250.
    # p2: property base 500 000 − 400 000 × 1.15 = 40 000, tax 20 % = 8 000;
    # foreign profits 10 000 × 20 % = 2 000; rent 30 000 produces 18 000 net
    # rental income but no withholding and no IR at that income level.
    assert simulation.calculate("impot_sur_le_revenu", "2025").tolist() == [
        pytest.approx(22_400),
        pytest.approx(0),
    ]
    assert simulation.calculate("impot_capitaux_mobiliers", "2025").tolist() == [
        pytest.approx(1_250),
        0,
    ]
    assert simulation.calculate("impot_plus_value_immobiliere", "2025").tolist() == [
        0,
        pytest.approx(8_000),
    ]
    assert simulation.calculate("impot_capitaux_etrangers", "2025").tolist() == [
        0,
        pytest.approx(2_000),
    ]
    assert simulation.calculate("impot_sur_le_revenu_menage", "2025")[
        0
    ] == pytest.approx(22_400 + 1_250 + 8_000 + 2_000)


def test_zero_input_ir_returns_zero_across_2007_to_2027():
    for year in range(2007, 2028):
        period = str(year)
        simulation = simulate(period)
        assert np.allclose(simulation.calculate("impot_sur_le_revenu", period), 0)
        assert np.allclose(
            simulation.calculate("impot_sur_le_revenu_menage", period), 0
        )


def test_rental_withholding_reconciliation_in_2025():
    simulation = simulate("2025", revenus_fonciers_bruts=42_000)
    assert simulation.calculate("retenue_fonciere_imputable", "2025")[
        0
    ] == pytest.approx(4_200)
    assert simulation.calculate("total_retenues_ir_imputables", "2025")[
        0
    ] == pytest.approx(4_200)
    assert simulation.calculate("remboursement_retenues_ir", "2025")[
        0
    ] == pytest.approx(4_200)

    simulation = simulate("2025")
    for variable in (
        "retenue_fonciere_imputable",
        "total_retenues_ir_imputables",
        "credit_retenues_ir",
        "remboursement_retenues_ir",
    ):
        assert simulation.calculate(variable, "2025")[0] == 0
