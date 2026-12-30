"""Historical IR parameters: effective dates, bases and the pre-2007 gate."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def _params(year):
    return SYSTEM.parameters(f"{year}-01-01").impot_revenu


def _simulate(year, gross, dependents=0, cotisations=0):
    situation = {
        "persons": {
            "Salarie": {
                "salaire_brut_global": {year: gross},
                "cotisations_sociales_obligatoires": {year: cotisations},
                "nombre_personnes_a_charge": {year: dependents},
            }
        },
        "households": {"Menage": {"adults": ["Salarie"]}},
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_2009_statutory_family_and_forfait_rate_effective_dates():
    """Regression guard pinning 2009 statutory family and forfait dates already on main."""
    # LF n° 40-08 pour 2009 (BO n° 5695 bis, p. 1695) raised the family tax
    # credit to 360 DH (cap 2 160 DH = 6 dependents) and the flat professional
    # expense rate to 20 % effective 2009-01-01.
    params = _params(2009)
    assert params.deductions.charges_famille.montant_par_personne == 360
    assert params.deductions.charges_famille.nombre_maximum_personnes == 6
    assert params.deductions.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)


def test_2010_scale_and_deductions():
    params = _params(2010)
    assert params.bareme.thresholds == [0, 30_000, 50_000, 60_000, 80_000, 180_000]
    assert params.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.38]
    assert params.deductions.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)
    assert params.deductions.frais_professionnels.plafond == pytest.approx(30_000)
    assert params.deductions.charges_famille.montant_par_personne == 360
    assert params.deductions.charges_famille.nombre_maximum_personnes == 6


def test_2023_professional_expense_switch():
    params = _params(2023).deductions.frais_professionnels
    assert params.taux_basse_remuneration == pytest.approx(0.35)
    assert params.taux_haute_remuneration == pytest.approx(0.25)
    assert params.seuil_taux_basse_remuneration == pytest.approx(78_000)
    assert params.plafond == pytest.approx(35_000)


def test_2025_scale_and_family_amounts():
    params = _params(2025)
    assert params.bareme.thresholds == [0, 40_000, 60_000, 80_000, 100_000, 180_000]
    assert params.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.37]
    assert params.deductions.charges_famille.montant_par_personne == 500
    assert _params(2026).deductions.charges_famille.montant_par_personne == 600


def test_2027_lf60_26_schedules_deductions_and_forfait():
    """LF n° 60-26 (BO n° 7568 bis) schedules, forfait and family deduction."""
    # Art. 247-XXXXVII (2027–2030 transitional) and art. 73-I modified (2031),
    # both from 2027-01-01 / 2031-01-01 per art. 7-IV-13°; art. 59-I-A and 74-I
    # per art. 7-IV-11° and 14°.
    expected = {
        2027: (
            [0, 60_000, 80_000, 100_000, 180_000],
            [0, 0.10, 0.20, 0.34, 0.37],
            [0, 5_000, 6_666.67, 8_333.33, 15_000],
        ),
        2028: (
            [0, 60_000, 100_000, 200_000],
            [0, 0.10, 0.25, 0.37],
            [0, 5_000, 8_333.33, 16_666.67],
        ),
        2029: (
            [0, 60_000, 130_000, 200_000],
            [0, 0.10, 0.20, 0.35],
            [0, 5_000, 10_833.33, 16_666.67],
        ),
        2030: (
            [0, 60_000, 150_000, 200_000],
            [0, 0.10, 0.20, 0.30],
            [0, 5_000, 12_500, 16_666.67],
        ),
        2031: (
            [0, 60_000, 150_000, 500_000],
            [0, 0.10, 0.20, 0.30],
            [0, 5_000, 12_500, 41_666.67],
        ),
    }
    for year, (thresholds, rates, monthly_thresholds) in expected.items():
        params = _params(year)
        assert params.bareme.thresholds == thresholds
        assert params.bareme.rates == rates
        assert params.bareme_mensuel.thresholds == monthly_thresholds
        assert params.bareme_mensuel.rates == rates
        assert (
            params.deductions.frais_professionnels.taux_basse_remuneration
            == pytest.approx(0.45)
        )
        assert (
            params.deductions.frais_professionnels.taux_haute_remuneration
            == pytest.approx(0.45)
        )
        assert params.deductions.frais_professionnels.plafond == pytest.approx(35_000)
        assert params.deductions.charges_famille.montant_par_personne == 700
        assert params.deductions.charges_famille.nombre_maximum_personnes == 6

    # The 2026 rules are unchanged.
    params_2026 = _params(2026)
    assert params_2026.bareme.thresholds == [
        0,
        40_000,
        60_000,
        80_000,
        100_000,
        180_000,
    ]
    assert params_2026.bareme.rates == [0, 0.10, 0.20, 0.30, 0.34, 0.37]
    assert (
        params_2026.deductions.frais_professionnels.taux_basse_remuneration
        == pytest.approx(0.35)
    )
    assert (
        params_2026.deductions.frais_professionnels.taux_haute_remuneration
        == pytest.approx(0.25)
    )
    assert params_2026.deductions.charges_famille.montant_par_personne == 600


def test_forfait_base_is_gross_before_social_contributions():
    # Art. 59-I applies the rate to gross taxable pay; social contributions are
    # deducted separately (art. 59-II).
    simulation = _simulate(2018, 120_000, cotisations=6_000)
    assert float(simulation.calculate("frais_professionnels", "2018")[0]) == 24_000
    assert float(simulation.calculate("salaire_net_imposable", "2018")[0]) == 90_000
    assert float(simulation.calculate("impot_sur_le_revenu", "2018")[0]) == 13_400

    simulation = _simulate(2025, 120_000, cotisations=5_937.60)
    assert float(simulation.calculate("frais_professionnels", "2025")[0]) == 30_000
    assert float(simulation.calculate("salaire_net_imposable", "2025")[0]) == (
        pytest.approx(84_062.40)
    )
    assert float(simulation.calculate("impot_sur_le_revenu", "2025")[0]) == (
        pytest.approx(7_218.72)
    )


def test_2010_salary_runs_with_supplied_contributions():
    simulation = _simulate(2010, 60_000)
    assert float(simulation.calculate("frais_professionnels", "2010")[0]) == 12_000
    assert float(simulation.calculate("impot_sur_le_revenu", "2010")[0]) == 1_800


def test_2007_and_2008_scale_deductions_and_ir():
    for year in (2007, 2008):
        params = _params(year)
        assert params.bareme.thresholds == [0, 24_000, 30_000, 45_000, 60_000, 120_000]
        assert params.bareme.rates == [0, 0.15, 0.25, 0.35, 0.40, 0.42]
        assert params.deductions.frais_professionnels.taux_2010_2022 == pytest.approx(
            0.17
        )
        assert params.deductions.frais_professionnels.plafond == pytest.approx(24_000)
        assert params.deductions.charges_famille.montant_par_personne == 180
        assert params.deductions.charges_famille.nombre_maximum_personnes == 6

    # 2007 salary 200,000 DH, 7 dependents (capped at 6 -> 1,080 DH):
    # frais_pro = min(200k * 17% = 34k, 24k) = 24,000 -> net = 176,000
    # IR brut = 0 + 6k*15% (900) + 15k*25% (3,750) + 15k*35% (5,250)
    #         + 60k*40% (24,000) + 56k*42% (23,520) = 57,420
    # IR net = 57,420 - 1,080 = 56,340
    sim = _simulate(2007, 200_000, dependents=7)
    assert float(sim.calculate("frais_professionnels", "2007")[0]) == pytest.approx(
        24_000
    )
    assert float(
        sim.calculate("deduction_charges_famille", "2007")[0]
    ) == pytest.approx(1_080)
    assert float(sim.calculate("ir_brut", "2007")[0]) == pytest.approx(57_420)
    assert float(sim.calculate("impot_sur_le_revenu", "2007")[0]) == pytest.approx(
        56_340
    )


def test_2009_scale_deductions_and_ir():
    params = _params(2009)
    assert params.bareme.thresholds == [0, 28_000, 40_000, 50_000, 60_000, 150_000]
    assert params.bareme.rates == [0, 0.12, 0.24, 0.34, 0.38, 0.40]
    assert params.deductions.frais_professionnels.taux_2010_2022 == pytest.approx(0.20)
    assert params.deductions.frais_professionnels.plafond == pytest.approx(28_000)
    assert params.deductions.charges_famille.montant_par_personne == 360
    assert params.deductions.charges_famille.nombre_maximum_personnes == 6

    # 2009 salary 200,000 DH, 2 dependents (720 DH):
    # frais_pro = min(200k * 20% = 40k, 28k) = 28,000 -> net = 172,000
    # IR brut = 0 + 12k*12% (1,440) + 10k*24% (2,400) + 10k*34% (3,400)
    #         + 90k*38% (34,200) + 22k*40% (8,800) = 50,240
    # IR net = 50,240 - 720 = 49,520
    sim = _simulate(2009, 200_000, dependents=2)
    assert float(sim.calculate("frais_professionnels", "2009")[0]) == pytest.approx(
        28_000
    )
    assert float(
        sim.calculate("deduction_charges_famille", "2009")[0]
    ) == pytest.approx(720)
    assert float(sim.calculate("ir_brut", "2009")[0]) == pytest.approx(50_240)
    assert float(sim.calculate("impot_sur_le_revenu", "2009")[0]) == pytest.approx(
        49_520
    )


def test_ir_before_2007_raises():
    simulation = _simulate(2006, 100_000)
    with pytest.raises(ValueError, match="2007"):
        simulation.calculate("frais_professionnels", "2006")
    with pytest.raises(ValueError, match="2007"):
        simulation.calculate("impot_sur_le_revenu", "2006")


def _simulate_person(year, **inputs):
    situation = {
        "persons": {
            "Contribuable": {name: {year: value} for name, value in inputs.items()}
        },
        "households": {"Menage": {"adults": ["Contribuable"]}},
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_2007_non_salary_parameter_anchors():
    """First verified year of each non-salarial rule, from LF 43-06 (BO 5487 bis)."""
    params = _params(2007)
    fonciers = params.revenus_categoriels.taux_et_seuils.revenus_fonciers
    mobiliers = params.revenus_categoriels.taux_et_seuils.capitaux_mobiliers
    patrimoine = params.revenus_categoriels.patrimoine
    deductions = params.deductions.globales

    assert fonciers.abattement == pytest.approx(0.40)
    assert mobiliers.taux_dividendes == pytest.approx(0.10)
    assert mobiliers.taux_interets == pytest.approx(0.30)
    assert mobiliers.taux_plus_values_cotees == pytest.approx(0.10)
    assert patrimoine.taux_plus_value_immobiliere == pytest.approx(0.20)
    assert patrimoine.seuil_exoneration_cessions == pytest.approx(60_000)
    assert patrimoine.duree_habitation_principale == pytest.approx(8)
    assert patrimoine.frais_acquisition_forfait == pytest.approx(0.15)
    assert deductions.taux_plafond_logement == pytest.approx(0.10)
    assert deductions.taux_plafond_retraite == pytest.approx(0.06)
    assert deductions.taux_plafond_retraite_salaire == pytest.approx(1.0)
    assert (
        params.regimes_professionnels.net_simplifie.abattement_centre_gestion
        == pytest.approx(0.15)
    )


def test_historical_non_salary_parameter_transitions():
    def mobiliers(year):
        return _params(year).revenus_categoriels.taux_et_seuils.capitaux_mobiliers

    def patrimoine(year):
        return _params(year).revenus_categoriels.patrimoine

    def deductions(year):
        return _params(year).deductions.globales

    def fonciers(year):
        return _params(year).revenus_categoriels.taux_et_seuils.revenus_fonciers

    # Listed securities gains: 10 % in 2007, 15 % from 2008.
    assert mobiliers(2007).taux_plus_values_cotees == pytest.approx(0.10)
    assert mobiliers(2008).taux_plus_values_cotees == pytest.approx(0.15)
    # Non-listed gains: 20 % from 2010.
    assert mobiliers(2010).taux_plus_values_non_cotees == pytest.approx(0.20)

    # Foreign capital income: 30 % in 2008-2010, 15 % from 2011; profits 20 %.
    assert patrimoine(2008).taux_revenus_capitaux_etrangers == pytest.approx(0.30)
    assert patrimoine(2010).taux_revenus_capitaux_etrangers == pytest.approx(0.30)
    assert patrimoine(2011).taux_revenus_capitaux_etrangers == pytest.approx(0.15)
    assert patrimoine(2008).taux_profits_capitaux_etrangers == pytest.approx(0.20)

    # Annual cession threshold: 60 000 DH in 2007, 140 000 DH from 17 May 2012.
    assert patrimoine(2007).seuil_exoneration_cessions == pytest.approx(60_000)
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
    # Yearly model: 2012 resolves to 1 January, 2013 to the new threshold.
    assert patrimoine(2012).seuil_exoneration_cessions == pytest.approx(60_000)
    assert patrimoine(2013).seuil_exoneration_cessions == pytest.approx(140_000)

    # Dividends: 10 % in 2007-2012, 15 % in 2013-2024, 12.5 % in 2025,
    # 11.25 % in 2026 and 10 % from 2027.
    assert mobiliers(2007).taux_dividendes == pytest.approx(0.10)
    assert mobiliers(2012).taux_dividendes == pytest.approx(0.10)
    assert mobiliers(2013).taux_dividendes == pytest.approx(0.15)
    assert mobiliers(2024).taux_dividendes == pytest.approx(0.15)
    assert mobiliers(2025).taux_dividendes == pytest.approx(0.125)
    assert mobiliers(2026).taux_dividendes == pytest.approx(0.1125)
    assert mobiliers(2027).taux_dividendes == pytest.approx(0.10)

    # Retirement premium ceiling: 6 % in 2007-2014, 10 % from 2015.
    assert deductions(2014).taux_plafond_retraite == pytest.approx(0.06)
    assert deductions(2014).taux_plafond_retraite_salaire == pytest.approx(1.0)
    assert deductions(2015).taux_plafond_retraite == pytest.approx(0.10)
    assert deductions(2015).taux_plafond_retraite_salaire == pytest.approx(0.50)

    # Rental withholding rates and reduced-rate threshold start in 2019.
    assert fonciers(2019).seuil_taux_reduit == pytest.approx(120_000)
    assert fonciers(2019).taux_reduit == pytest.approx(0.10)
    assert fonciers(2019).taux_normal == pytest.approx(0.15)

    # Main residence: 8 years in 2007-2022, 5 years from 2023.
    assert patrimoine(2022).duree_habitation_principale == pytest.approx(8)
    assert patrimoine(2023).duree_habitation_principale == pytest.approx(5)

    # Withholding threshold and liberatory 20 % rental option start in 2025.
    assert fonciers(2025).seuil_exoneration_retenue == pytest.approx(40_000)
    assert deductions(2025).taux_foncier_liberatoire == pytest.approx(0.20)


def test_2007_non_salary_simulations():
    capital = _simulate_person(
        2007,
        dividendes_bruts=100_000,
        interets_bruts=100_000,
        plus_values_actions_cotees=100_000,
    )
    assert float(capital.calculate("impot_dividendes", "2007")[0]) == 10_000
    assert float(capital.calculate("impot_interets", "2007")[0]) == 30_000
    assert float(capital.calculate("impot_plus_values", "2007")[0]) == 10_000
    assert float(capital.calculate("impot_capitaux_mobiliers", "2007")[0]) == 50_000
    assert float(capital.calculate("revenu_global_imposable", "2007")[0]) == 0

    rental = _simulate_person(2007, revenus_fonciers_bruts=100_000)
    assert float(rental.calculate("revenu_foncier_net", "2007")[0]) == 60_000

    sale = _simulate_person(
        2007, prix_cession_immobilier=200_000, prix_acquisition_immobilier=100_000
    )
    assert (
        float(sale.calculate("plus_value_immobiliere_imposable", "2007")[0]) == 85_000
    )
    assert float(sale.calculate("impot_plus_value_immobiliere", "2007")[0]) == 17_000

    # 60 000 DH annual cession threshold: 60 000 exempt, 60 001 taxed.
    for prix, expected_profit, expected_tax in (
        (60_000, 0, 0),
        (60_001, 14_001, 2_800.20),
    ):
        simulation = _simulate_person(
            2007, prix_cession_immobilier=prix, prix_acquisition_immobilier=40_000
        )
        assert float(
            simulation.calculate("plus_value_immobiliere_imposable", "2007")[0]
        ) == pytest.approx(expected_profit)
        assert float(
            simulation.calculate("impot_plus_value_immobiliere", "2007")[0]
        ) == pytest.approx(expected_tax)

    # Main residence: 7 years taxed, 8 years exempt.
    for years, expected_profit in ((7, 540_000), (8, 0)):
        simulation = _simulate_person(
            2007,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=years,
        )
        assert float(
            simulation.calculate("plus_value_immobiliere_imposable", "2007")[0]
        ) == pytest.approx(expected_profit)
        assert float(
            simulation.calculate("impot_plus_value_immobiliere", "2007")[0]
        ) == pytest.approx(expected_profit * 0.20)


def test_2012_2013_2023_property_threshold_and_residence():
    # 2012 resolves the 60 000 DH threshold on 1 January 2012; the
    # 140 000 DH threshold applies from 2013 in the annual model.
    for year, expected_profit, expected_tax in (
        (2012, 42_500, 8_500),
        (2013, 0, 0),
    ):
        simulation = _simulate_person(
            year,
            prix_cession_immobilier=100_000,
            prix_acquisition_immobilier=50_000,
            total_cessions_immobilieres_annee=100_000,
        )
        assert float(
            simulation.calculate("plus_value_immobiliere_imposable", str(year))[0]
        ) == pytest.approx(expected_profit)
        assert float(
            simulation.calculate("impot_plus_value_immobiliere", str(year))[0]
        ) == pytest.approx(expected_tax)

    # Main residence: 4 years taxed, 5 years exempt from 2023.
    for years, expected_profit in ((4, 540_000), (5, 0)):
        simulation = _simulate_person(
            2023,
            prix_cession_immobilier=1_000_000,
            prix_acquisition_immobilier=400_000,
            habitation_principale_cedee=True,
            annees_detention_habitation=years,
        )
        assert float(
            simulation.calculate("plus_value_immobiliere_imposable", "2023")[0]
        ) == pytest.approx(expected_profit)
        assert float(
            simulation.calculate("impot_plus_value_immobiliere", "2023")[0]
        ) == pytest.approx(expected_profit * 0.20)


def test_foreign_income_and_capital_from_2008():
    income = _simulate_person(2008, revenus_etrangers_bruts=50_000)
    assert float(income.calculate("revenu_global_imposable", "2008")[0]) == 50_000
    # 2008 barème on 50 000 DH: 6 000 × 15 % + 15 000 × 25 %
    # + 5 000 × 35 % = 6 400 DH.
    assert float(income.calculate("impot_sur_le_revenu", "2008")[0]) == 6_400

    # 2008-2010: 30 % on foreign capital income, 20 % on foreign capital profits.
    foreign_2008 = _simulate_person(
        2008,
        revenus_capitaux_etrangers_bruts=100_000,
        profits_capitaux_etrangers=50_000,
    )
    assert float(
        foreign_2008.calculate("impot_capitaux_etrangers", "2008")[0]
    ) == pytest.approx(40_000)

    # From 2011: 15 % on foreign capital income, 20 % on foreign profits.
    foreign_2011 = _simulate_person(
        2011,
        revenus_capitaux_etrangers_bruts=100_000,
        profits_capitaux_etrangers=50_000,
    )
    assert float(
        foreign_2011.calculate("impot_capitaux_etrangers", "2011")[0]
    ) == pytest.approx(25_000)


def test_historical_article_28_deductions_and_full_salary_deduction():
    # Housing loan interest capped at 10 % of global income since 2007.
    housing = _simulate_person(
        2007, revenu_professionnel_net=100_000, interets_pret_logement=50_000
    )
    assert float(
        housing.calculate("deductions_revenu_global", "2007")[0]
    ) == pytest.approx(10_000)
    assert float(
        housing.calculate("revenu_imposable_apres_deductions", "2007")[0]
    ) == pytest.approx(90_000)
    # 2007 barème on 90 000 DH: 900 + 3 750 + 5 250 + 12 000 = 21 900 DH.
    assert float(housing.calculate("impot_sur_le_revenu", "2007")[0]) == 21_900

    # Retirement premiums: 6 % of global income in 2007-2014, 10 % from 2015.
    for year in (2007, 2014):
        simulation = _simulate_person(
            year, revenu_professionnel_net=100_000, primes_assurance_retraite=20_000
        )
        assert float(
            simulation.calculate("deductions_revenu_global", str(year))[0]
        ) == pytest.approx(6_000)
    simulation_2015 = _simulate_person(
        2015, revenu_professionnel_net=100_000, primes_assurance_retraite=20_000
    )
    assert float(
        simulation_2015.calculate("deductions_revenu_global", "2015")[0]
    ) == pytest.approx(10_000)

    # Salary-only: full net salary in 2007-2014, 50 % from 2015.
    salary_2007 = _simulate_person(
        2007, salaire_brut_global=100_000, primes_assurance_retraite=100_000
    )
    assert float(salary_2007.calculate("salaire_net_imposable", "2007")[0]) == (
        pytest.approx(83_000)
    )
    assert float(
        salary_2007.calculate("deductions_revenu_global", "2007")[0]
    ) == pytest.approx(83_000)
    salary_2015 = _simulate_person(
        2015, salaire_brut_global=100_000, primes_assurance_retraite=50_000
    )
    assert float(salary_2015.calculate("salaire_net_imposable", "2015")[0]) == (
        pytest.approx(80_000)
    )
    assert float(
        salary_2015.calculate("deductions_revenu_global", "2015")[0]
    ) == pytest.approx(40_000)


def test_2025_liberatory_rental_option_simulation():
    simulation = _simulate_person(
        2025, revenus_fonciers_bruts=100_000, option_foncier_liberatoire=True
    )
    assert float(
        simulation.calculate("impot_foncier_liberatoire", "2025")[0]
    ) == pytest.approx(20_000)
    assert float(simulation.calculate("revenu_global_imposable", "2025")[0]) == 0
    assert float(simulation.calculate("impot_sur_le_revenu", "2025")[0]) == 0
