"""Droits d'enregistrement sur les sociétés et gating temporel."""

import pytest
from openfisca_core.simulation_builder import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

SYSTEM = CountryTaxBenefitSystem()


def _company(**inputs):
    situation = {
        "persons": {"Gerant": {}},
        "companies": {
            "Societe": {
                "membres": ["Gerant"],
                **{name: {2026: value} for name, value in inputs.items()},
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_company_built_property():
    simulation = _company(
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=2_000_000,
    )
    assert float(
        simulation.calculate("droits_enregistrement_societe", "2026")[0]
    ) == pytest.approx(80_000)
    assert float(
        simulation.calculate("frais_conservation_fonciere_societe", "2026")[0]
    ) == pytest.approx(30_100)


def test_company_certificate_is_optional():
    simulation = _company(
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=2_000_000,
        demande_certificat_propriete_societe=True,
    )
    assert float(
        simulation.calculate("frais_acquisition_immobiliere_totaux_societe", "2026")[0]
    ) == pytest.approx(110_200)


def test_cash_capital_contribution_is_exempt():
    simulation = _company(apport_capital_numeraires=1_000_000)
    assert (
        float(
            simulation.calculate("droits_enregistrement_constitution_societe", "2026")[
                0
            ]
        )
        == 0
    )


def test_non_exempt_contribution_under_500k_pays_fixed_duty():
    simulation = _company(apport_capital_non_exonere=100_000)
    assert float(
        simulation.calculate("droits_enregistrement_constitution_societe", "2026")[0]
    ) == pytest.approx(1_000)


def test_non_exempt_contribution_above_500k_pays_half_percent():
    simulation = _company(apport_capital_non_exonere=1_000_000)
    assert float(
        simulation.calculate("droits_enregistrement_constitution_societe", "2026")[0]
    ) == pytest.approx(5_000)


def test_conservation_before_2016_is_zero_and_2016_uses_the_published_tariff():
    before = _company_at(
        2015,
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=1_000_000,
    )
    assert (
        float(before.calculate("frais_conservation_fonciere_societe", "2015")[0]) == 0
    )
    boundary = _company_at(
        2016,
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=1_000_000,
    )
    assert float(
        boundary.calculate("frais_conservation_fonciere_societe", "2016")[0]
    ) == pytest.approx(15_100)


def test_fixed_duty_boundary_at_500_000():
    simulation = _company(apport_capital_non_exonere=500_000)
    assert float(
        simulation.calculate("droits_enregistrement_constitution_societe", "2026")[0]
    ) == pytest.approx(1_000)


def test_half_percent_above_the_fixed_duty_band():
    simulation = _company(apport_capital_non_exonere=600_000)
    assert float(
        simulation.calculate("droits_enregistrement_constitution_societe", "2026")[0]
    ) == pytest.approx(3_000)


def _household(**inputs):
    situation = {
        "persons": {"Parent": {}},
        "households": {
            "Menage": {
                "adults": ["Parent"],
                **{name: {2026: value} for name, value in inputs.items()},
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def test_surcharge_threshold_boundary():
    at_threshold = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=300_000,
        paiement_par_moyen_tracable=False,
    )
    above = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=300_001,
        paiement_par_moyen_tracable=False,
    )
    assert float(
        at_threshold.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(12_000)
    assert float(above.calculate("droits_enregistrement", "2026")[0]) == pytest.approx(
        18_000.06
    )


def _household_at(year, **inputs):
    situation = {
        "persons": {"Parent": {}},
        "households": {
            "Menage": {
                "adults": ["Parent"],
                **{name: {year: value} for name, value in inputs.items()},
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


def _company_at(year, **inputs):
    situation = {
        "persons": {"Gerant": {}},
        "companies": {
            "Societe": {
                "membres": ["Gerant"],
                **{name: {year: value} for name, value in inputs.items()},
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


@pytest.mark.parametrize(
    ("input_name", "value"),
    [
        ("valeur_bien_acquis", 1_000_000),
        ("type_acquisition_immobiliere", "immeuble_bati"),
        ("paiement_par_moyen_tracable", False),
        ("demande_certificat_propriete", True),
        ("valeur_bien_acquis_2", 1_000_000),
    ],
)
def test_household_single_registration_input_before_2007_raises(input_name, value):
    simulation = _household_at(2006, **{input_name: value})
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate("droits_enregistrement", "2006")


@pytest.mark.parametrize(
    ("input_name", "value"),
    [
        ("valeur_bien_acquis", 1_000_000),
        ("type_acquisition_immobiliere", "immeuble_bati"),
        ("paiement_par_moyen_tracable", False),
        ("demande_certificat_propriete", True),
        ("valeur_bien_acquis_2", 1_000_000),
    ],
)
def test_household_conservation_inputs_before_2016_return_zero(input_name, value):
    simulation = _household_at(2015, **{input_name: value})
    assert float(simulation.calculate("frais_conservation_fonciere", "2015")[0]) == 0


@pytest.mark.parametrize(
    ("output", "input_name", "value"),
    [
        ("droits_enregistrement_societe", "valeur_bien_acquis_societe", 1_000_000),
        (
            "droits_enregistrement_societe",
            "type_acquisition_immobiliere_societe",
            "immeuble_bati",
        ),
        (
            "droits_enregistrement_societe",
            "paiement_par_moyen_tracable_societe",
            False,
        ),
        (
            "droits_enregistrement_societe",
            "demande_certificat_propriete_societe",
            True,
        ),
        (
            "droits_enregistrement_societe",
            "valeur_bien_acquis_societe_2",
            1_000_000,
        ),
        (
            "droits_enregistrement_constitution_societe",
            "apport_capital_non_exonere",
            1_000_000,
        ),
        (
            "droits_enregistrement_constitution_societe",
            "apport_capital_numeraires",
            1_000_000,
        ),
        (
            "droits_enregistrement_constitution_societe",
            "apport_capital_prime_emission",
            1_000_000,
        ),
        (
            "droits_enregistrement_constitution_societe",
            "passif_apport_immeuble_bati",
            1_000_000,
        ),
    ],
)
def test_company_single_registration_input_before_2007_raises(
    output, input_name, value
):
    simulation = _company_at(2006, **{input_name: value})
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate(output, "2006")


@pytest.mark.parametrize(
    ("input_name", "value"),
    [
        ("valeur_bien_acquis_societe", 1_000_000),
        ("type_acquisition_immobiliere_societe", "immeuble_bati"),
        ("paiement_par_moyen_tracable_societe", False),
        ("demande_certificat_propriete_societe", True),
        ("valeur_bien_acquis_societe_2", 1_000_000),
    ],
)
def test_company_conservation_inputs_before_2016_return_zero(input_name, value):
    simulation = _company_at(2015, **{input_name: value})
    assert (
        float(simulation.calculate("frais_conservation_fonciere_societe", "2015")[0])
        == 0
    )


def test_defaults_before_modelled_starts_return_zero():
    for year in (2006, 2015, 2020):
        household = _household_at(year)
        assert float(household.calculate("droits_enregistrement", str(year))[0]) == 0
        assert (
            float(household.calculate("frais_conservation_fonciere", str(year))[0]) == 0
        )
        company = _company_at(year)
        for variable in (
            "droits_enregistrement_societe",
            "frais_conservation_fonciere_societe",
            "droits_enregistrement_constitution_societe",
        ):
            assert float(company.calculate(variable, str(year))[0]) == 0


def test_household_registration_guard_is_vectorized_over_entities():
    situation = {
        "persons": {"Clean": {}, "Dirty": {}},
        "households": {
            "clean": {"adults": ["Clean"]},
            "dirty": {
                "adults": ["Dirty"],
                "valeur_bien_acquis": {2006: 1_000_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate("droits_enregistrement", "2006")


def test_company_registration_and_capital_guards_are_vectorized():
    situation = {
        "persons": {"Gerant1": {}, "Gerant2": {}},
        "companies": {
            "clean": {"membres": ["Gerant1"]},
            "dirty": {
                "membres": ["Gerant2"],
                "type_acquisition_immobiliere_societe": {2006: "immeuble_bati"},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate("droits_enregistrement_societe", "2006")

    situation = {
        "persons": {"Gerant1": {}, "Gerant2": {}},
        "companies": {
            "clean": {"membres": ["Gerant1"]},
            "cash": {
                "membres": ["Gerant2"],
                "apport_capital_numeraires": {2006: 1_000_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate("droits_enregistrement_constitution_societe", "2006")


def test_conservation_pre_2016_inputs_are_zero_over_entities():
    situation = {
        "persons": {"Clean": {}, "Dirty": {}},
        "households": {
            "clean": {"adults": ["Clean"]},
            "dirty": {
                "adults": ["Dirty"],
                "type_acquisition_immobiliere": {2015: "immeuble_bati"},
                "valeur_bien_acquis": {2015: 1_000_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert simulation.calculate("frais_conservation_fonciere", "2015") == pytest.approx(
        [0, 0]
    )

    situation = {
        "persons": {"Gerant1": {}, "Gerant2": {}},
        "companies": {
            "clean": {"membres": ["Gerant1"]},
            "dirty": {
                "membres": ["Gerant2"],
                "type_acquisition_immobiliere_societe": {2015: "immeuble_bati"},
                "valeur_bien_acquis_societe": {2015: 1_000_000},
            },
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert simulation.calculate(
        "frais_conservation_fonciere_societe", "2015"
    ) == pytest.approx([0, 0])


@pytest.mark.parametrize(
    ("output", "input_name", "value"),
    [
        ("droits_enregistrement", "valeur_bien_acquis", -1),
        ("droits_enregistrement_societe", "valeur_bien_acquis_societe", -1),
        (
            "droits_enregistrement_constitution_societe",
            "apport_capital_non_exonere",
            -1,
        ),
        (
            "droits_enregistrement_constitution_societe",
            "apport_capital_numeraires",
            -1,
        ),
    ],
)
def test_negative_pre_2007_inputs_raise(output, input_name, value):
    if output.endswith("_societe"):
        simulation = _company_at(2006, **{input_name: value})
    else:
        simulation = _household_at(2006, **{input_name: value})
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate(output, "2006")


def test_negative_inputs_in_modelled_years_are_clamped():
    household = _household_at(
        2014,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=-1,
    )
    assert float(household.calculate("droits_enregistrement", "2014")[0]) == 0
    company = _company_at(
        2014,
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=-1,
        apport_capital_non_exonere=-500_000,
        apport_capital_numeraires=-500_000,
    )
    assert float(company.calculate("droits_enregistrement_societe", "2014")[0]) == 0
    assert (
        float(
            company.calculate("droits_enregistrement_constitution_societe", "2014")[0]
        )
        == 0
    )


def _household_with_date(date_str, **inputs):
    situation = {
        "persons": {"Parent": {}},
        "households": {
            "Menage": {
                "adults": ["Parent"],
                "date_acte_enregistrement": {"ETERNITY": date_str},
                **{name: {2026: value} for name, value in inputs.items()},
            }
        },
    }
    return SimulationBuilder().build_from_dict(SYSTEM, situation)


@pytest.mark.parametrize(
    ("date_str", "expected"),
    [("2026-06-30", 40_000), ("2026-07-01", 60_000)],
)
def test_two_percent_surcharge_starts_on_1_july_2026(date_str, expected):
    simulation = _household_with_date(
        date_str,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        paiement_par_moyen_tracable=False,
    )
    assert simulation.calculate("droits_enregistrement", "2026")[0] == pytest.approx(
        expected
    )


def test_fonds_de_commerce_has_no_300k_threshold_for_the_surcharge():
    simulation = _household_with_date(
        "2026-07-01",
        type_acquisition_immobiliere="fonds_commerce",
        valeur_bien_acquis=200_000,
        paiement_par_moyen_tracable=False,
    )
    assert simulation.calculate("droits_enregistrement", "2026")[0] == pytest.approx(
        16_000
    )

    simulation = _household_with_date(
        "2026-07-01",
        type_acquisition_immobiliere="fonds_commerce",
        valeur_bien_acquis=200_000,
        paiement_par_moyen_tracable=True,
    )
    assert simulation.calculate("droits_enregistrement", "2026")[0] == pytest.approx(
        12_000
    )


def test_built_property_under_300k_is_not_surcharged():
    simulation = _household_with_date(
        "2026-07-01",
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=200_000,
        paiement_par_moyen_tracable=False,
    )
    assert simulation.calculate("droits_enregistrement", "2026")[0] == pytest.approx(
        8_000
    )


def test_cash_apport_is_not_added_to_the_taxable_capital_base():
    simulation = _company_at(
        2026,
        apport_capital_numeraires=1_000_000,
        apport_capital_non_exonere=100_000,
    )
    assert simulation.calculate("droits_enregistrement_constitution_societe", "2026")[
        0
    ] == pytest.approx(1_000)

    simulation = _company_at(
        2026,
        apport_capital_numeraires=1_000_000,
        apport_capital_non_exonere=1_000_000,
    )
    assert simulation.calculate("droits_enregistrement_constitution_societe", "2026")[
        0
    ] == pytest.approx(5_000)


def test_cash_only_apport_at_low_value_is_exempt():
    for amount in (100_000, 499_999, 1_000_000):
        simulation = _company_at(2026, apport_capital_numeraires=amount)
        assert (
            simulation.calculate("droits_enregistrement_constitution_societe", "2026")[
                0
            ]
            == 0
        )


def test_capital_threshold_uses_total_subscribed_capital():
    # Total 500,000 → fixed duty; total 600,000 → 0.5 % on 100,000 = 500,
    # raised to the 1,000 DH capital minimum.
    for cash, non_exempt, expected in (
        (400_000, 100_000, 1_000),
        (500_000, 100_000, 1_000),
        (1_000_000, 300_000, 1_500),
    ):
        simulation = _company_at(
            2026,
            apport_capital_numeraires=cash,
            apport_capital_non_exonere=non_exempt,
        )
        assert simulation.calculate(
            "droits_enregistrement_constitution_societe", "2026"
        )[0] == pytest.approx(expected)


def test_capital_threshold_includes_cash_at_the_boundary():
    for cash, non_exempt, expected in (
        (200_000, 300_000, 1_000),
        (200_001, 300_000, 1_500),
    ):
        simulation = _company_at(
            2026,
            apport_capital_numeraires=cash,
            apport_capital_non_exonere=non_exempt,
        )
        assert simulation.calculate(
            "droits_enregistrement_constitution_societe", "2026"
        )[0] == pytest.approx(expected)


def test_negative_cash_apport_cannot_cancel_a_positive_apport():
    simulation = _company_at(
        2026,
        apport_capital_numeraires=-100_001,
        apport_capital_non_exonere=100_000,
    )
    assert simulation.calculate("droits_enregistrement_constitution_societe", "2026")[
        0
    ] == pytest.approx(1_000)


def test_company_untraceable_fonds_uses_the_act_date():
    simulation = _company_at(
        2026,
        type_acquisition_immobiliere_societe="fonds_commerce",
        valeur_bien_acquis_societe=200_000,
        paiement_par_moyen_tracable_societe=False,
    )
    assert simulation.calculate("droits_enregistrement_societe", "2026")[
        0
    ] == pytest.approx(16_000)

    situation = {
        "persons": {"Gerant": {}},
        "companies": {
            "Societe": {
                "membres": ["Gerant"],
                "type_acquisition_immobiliere_societe": {"2026": "fonds_commerce"},
                "valeur_bien_acquis_societe": {"2026": 200_000},
                "paiement_par_moyen_tracable_societe": {"2026": False},
                "date_acte_enregistrement_societe": {"ETERNITY": "2026-06-01"},
            }
        },
    }
    simulation = SimulationBuilder().build_from_dict(SYSTEM, situation)
    assert simulation.calculate("droits_enregistrement_societe", "2026")[
        0
    ] == pytest.approx(12_000)


@pytest.mark.parametrize(
    ("input_name", "value"),
    [
        ("type_acte_transmission", "donation"),
        ("valeur_biens_transmis", 1_000_000),
        ("passif_successoral", 1_000),
        ("lien_parente_donateur", "ligne_directe"),
        ("nature_bien_transmis", "immeuble_bati"),
    ],
)
def test_transmission_single_input_before_2026_raises(input_name, value):
    simulation = _household_at(2025, **{input_name: value})
    with pytest.raises(ValueError, match="Transmission duties"):
        simulation.calculate("droits_transmission_gratuite", "2025")


def test_transmission_without_input_before_2026_is_zero():
    simulation = _household_at(2025)
    assert float(simulation.calculate("droits_transmission_gratuite", "2025")[0]) == 0
    assert float(simulation.calculate("droits_mutation_par_deces", "2025")[0]) == 0


def test_mixed_payment_applies_2_percent_only_to_cash_portion_household_and_company():
    # Built property 1M DH with 200k cash -> 4% * 1M + 2% * 200k = 44,000 DH.
    hh_default_tracable = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        montant_paye_en_especes=200_000,
    )
    hh_false_tracable = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        paiement_par_moyen_tracable=False,
        montant_paye_en_especes=200_000,
    )
    assert float(
        hh_default_tracable.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(44_000)
    assert float(
        hh_false_tracable.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(44_000)

    comp = _company(
        type_acquisition_immobiliere_societe="terrain_nu",
        valeur_bien_acquis_societe=1_000_000,
        montant_paye_en_especes_societe=300_000,
    )
    # 5% * 1M + 2% * 300k = 56,000 DH.
    assert float(
        comp.calculate("droits_enregistrement_societe", "2026")[0]
    ) == pytest.approx(56_000)


def test_omitted_references_charges_2_percent_on_full_price():
    # Even if a partial cash amount is supplied, omitted references on the deed
    # trigger 2% on the entire transaction price (CGI art. 133-III, 1st dash).
    hh = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        montant_paye_en_especes=100_000,
        references_paiement_omises=True,
    )
    assert float(hh.calculate("droits_enregistrement", "2026")[0]) == pytest.approx(
        60_000
    )

    comp = _company(
        type_acquisition_immobiliere_societe="fonds_commerce",
        valeur_bien_acquis_societe=200_000,
        references_paiement_omises_societe=True,
    )
    # 6% * 200k + 2% * 200k = 16,000 DH (no 300k threshold on fonds_commerce).
    assert float(
        comp.calculate("droits_enregistrement_societe", "2026")[0]
    ) == pytest.approx(16_000)


def test_mixed_payment_respects_300k_total_price_threshold_and_july_2026_date():
    # Real estate at exactly 300,000 DH -> 0 surcharge despite cash portion.
    at_300k = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=300_000,
        montant_paye_en_especes=100_000,
    )
    assert float(
        at_300k.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(12_000)

    # Real estate at 300,001 DH -> total price > 300k, so 2% on 50k cash = 1,000 DH.
    above_300k = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=300_001,
        montant_paye_en_especes=50_000,
    )
    assert float(
        above_300k.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(13_000.04)

    # Act concluded on 2026-06-30 (before 2026-07-01 entry into force) -> 0 surcharge.
    before_july = SimulationBuilder().build_from_dict(
        SYSTEM,
        {
            "persons": {"Parent": {}},
            "households": {
                "Menage": {
                    "adults": ["Parent"],
                    "type_acquisition_immobiliere": {"2026": "immeuble_bati"},
                    "valeur_bien_acquis": {"2026": 1_000_000},
                    "montant_paye_en_especes": {"2026": 200_000},
                    "references_paiement_omises": {"2026": True},
                    "date_acte_enregistrement": {"ETERNITY": "2026-06-30"},
                }
            },
        },
    )
    assert float(
        before_july.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(40_000)


def test_mixed_payment_clipping_and_negative_inputs():
    # Cash > total value is clipped to total value.
    clipped = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=500_000,
        montant_paye_en_especes=900_000,
    )
    assert float(
        clipped.calculate("droits_enregistrement", "2026")[0]
    ) == pytest.approx(30_000)

    # Negative cash is clamped to 0.
    neg = _household(
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=500_000,
        montant_paye_en_especes=-100_000,
    )
    assert float(neg.calculate("droits_enregistrement", "2026")[0]) == pytest.approx(
        20_000
    )


@pytest.mark.parametrize(
    ("entity_fn", "var_out", "input_name", "value"),
    [
        (_household_at, "droits_enregistrement", "montant_paye_en_especes", 50_000),
        (_household_at, "droits_enregistrement", "references_paiement_omises", True),
        (
            _company_at,
            "droits_enregistrement_societe",
            "montant_paye_en_especes_societe",
            50_000,
        ),
        (
            _company_at,
            "droits_enregistrement_societe",
            "references_paiement_omises_societe",
            True,
        ),
    ],
)
def test_art_133_III_inputs_before_2007_raise(entity_fn, var_out, input_name, value):
    simulation = entity_fn(2006, **{input_name: value})
    with pytest.raises(ValueError, match="Registration duties"):
        simulation.calculate(var_out, "2006")


def test_registration_duties_backdated_2021_2025_without_2026_surcharge():
    # Even with non-traceable / cash inputs, the LF 50-25 2 % surcharge does not exist in 2021-2025.
    hh = _household_at(
        2021,
        type_acquisition_immobiliere="terrain_nu",
        valeur_bien_acquis=1_000_000,
        paiement_par_moyen_tracable=False,
        montant_paye_en_especes=500_000,
        references_paiement_omises=True,
    )
    assert float(hh.calculate("droits_enregistrement", "2021")[0]) == pytest.approx(
        50_000
    )
    assert float(
        hh.calculate("frais_conservation_fonciere", "2021")[0]
    ) == pytest.approx(15_100)

    comp = _company_at(2021, apport_capital_non_exonere=1_000_000)
    assert float(
        comp.calculate("droits_enregistrement_constitution_societe", "2021")[0]
    ) == pytest.approx(5_000)


def test_terrain_nu_historical_2012_to_2017_bo_dates():
    enr_2012 = SYSTEM.parameters(
        "2012-05-17"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    enr_2017_before = SYSTEM.parameters(
        "2017-06-11"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    enr_2017_after = SYSTEM.parameters(
        "2017-06-12"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    assert enr_2012.terrain_nu == pytest.approx(0.04)
    assert enr_2017_before.terrain_nu == pytest.approx(0.04)
    assert enr_2017_after.terrain_nu == pytest.approx(0.05)


def test_2007_acquisition_rates_minimum_and_stock():
    for nature, expected in (
        ("immeuble_bati", 25_000),
        ("terrain_nu", 25_000),
        ("fonds_commerce", 50_000),
    ):
        simulation = _company_at(
            2007,
            type_acquisition_immobiliere_societe=nature,
            valeur_bien_acquis_societe=1_000_000,
        )
        assert float(
            simulation.calculate("droits_enregistrement_societe", "2007")[0]
        ) == pytest.approx(expected)

    with_inventory = _company_at(
        2007,
        type_acquisition_immobiliere_societe="fonds_commerce",
        valeur_bien_acquis_societe=1_000_000,
        valeur_marchandises_stock_societe=500_000,
        inventaire_detaille_marchandises_stock_societe=True,
    )
    # 500,000 at 5 % + 500,000 at 1 % = 30,000 DH.
    assert float(
        with_inventory.calculate("droits_enregistrement_societe", "2007")[0]
    ) == pytest.approx(30_000)

    without_inventory = _company_at(
        2007,
        type_acquisition_immobiliere_societe="fonds_commerce",
        valeur_bien_acquis_societe=1_000_000,
        valeur_marchandises_stock_societe=500_000,
    )
    assert float(
        without_inventory.calculate("droits_enregistrement_societe", "2007")[0]
    ) == pytest.approx(50_000)

    small = _household_at(
        2007,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000,
    )
    assert float(small.calculate("droits_enregistrement", "2007")[0]) == pytest.approx(
        100
    )


def test_2007_capital_has_no_fixed_duty_and_uses_minimum():
    # 0.5 % of 300,000 = 1,500 DH, above the 1,000 DH constitution minimum:
    # a fixed duty would have produced 1,000 DH if it existed in 2007.
    company = _company_at(2007, apport_capital_numeraires=300_000)
    assert float(
        company.calculate("droits_enregistrement_constitution_societe", "2007")[0]
    ) == pytest.approx(1_500)

    small = _company_at(2007, apport_capital_numeraires=100_000)
    assert float(
        small.calculate("droits_enregistrement_constitution_societe", "2007")[0]
    ) == pytest.approx(1_000)


def test_2008_rates_stock_and_capital():
    for nature, expected in (
        ("immeuble_bati", 30_000),
        ("terrain_nu", 30_000),
        ("fonds_commerce", 60_000),
    ):
        simulation = _company_at(
            2008,
            type_acquisition_immobiliere_societe=nature,
            valeur_bien_acquis_societe=1_000_000,
        )
        assert float(
            simulation.calculate("droits_enregistrement_societe", "2008")[0]
        ) == pytest.approx(expected)

    stock = _company_at(
        2008,
        type_acquisition_immobiliere_societe="fonds_commerce",
        valeur_bien_acquis_societe=1_000_000,
        valeur_marchandises_stock_societe=500_000,
        inventaire_detaille_marchandises_stock_societe=True,
    )
    # 500,000 at 6 % + 500,000 at 1.5 % = 37,500 DH.
    assert float(stock.calculate("droits_enregistrement_societe", "2008")[0]) == (
        pytest.approx(37_500)
    )

    capital = _company_at(2008, apport_capital_numeraires=1_000_000)
    assert float(
        capital.calculate("droits_enregistrement_constitution_societe", "2008")[0]
    ) == pytest.approx(15_000)


def test_mid_year_rate_boundaries_are_dated_in_parameters():
    enr_2012_before = SYSTEM.parameters(
        "2012-05-16"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    enr_2012_after = SYSTEM.parameters(
        "2012-05-17"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    enr_2017_before = SYSTEM.parameters(
        "2017-06-11"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    enr_2017_after = SYSTEM.parameters(
        "2017-06-12"
    ).fiscalite_indirecte.droits_enregistrement.enregistrement
    assert enr_2012_before.immeuble_bati == pytest.approx(0.03)
    assert enr_2012_after.immeuble_bati == pytest.approx(0.04)
    assert enr_2012_before.terrain_nu == pytest.approx(0.03)
    assert enr_2012_after.terrain_nu == pytest.approx(0.04)
    assert enr_2017_before.terrain_nu == pytest.approx(0.04)
    assert enr_2017_after.terrain_nu == pytest.approx(0.05)
    assert enr_2017_after.immeuble_bati == pytest.approx(0.04)


def test_2014_period_acquisition_capital_and_conservation():
    for nature, expected in (
        ("immeuble_bati", 40_000),
        ("terrain_nu", 40_000),
        ("fonds_commerce", 60_000),
    ):
        simulation = _household_at(
            2014,
            type_acquisition_immobiliere=nature,
            valeur_bien_acquis=1_000_000,
        )
        assert float(simulation.calculate("droits_enregistrement", "2014")[0]) == (
            pytest.approx(expected)
        )
        assert (
            float(simulation.calculate("frais_conservation_fonciere", "2014")[0]) == 0
        )
        assert float(
            simulation.calculate("frais_acquisition_immobiliere_totaux", "2014")[0]
        ) == pytest.approx(expected)

    small = _company_at(2014, apport_capital_non_exonere=100_000)
    assert float(
        small.calculate("droits_enregistrement_constitution_societe", "2014")[0]
    ) == pytest.approx(1_000)
    large = _company_at(2014, apport_capital_non_exonere=1_000_000)
    assert float(
        large.calculate("droits_enregistrement_constitution_societe", "2014")[0]
    ) == pytest.approx(15_000)
    cash = _company_at(2014, apport_capital_numeraires=1_000_000)
    assert float(
        cash.calculate("droits_enregistrement_constitution_societe", "2014")[0]
    ) == pytest.approx(15_000)


def test_2018_capital_rate_and_art_129_exemptions():
    company = _company_at(2018, apport_capital_non_exonere=1_000_000)
    assert float(
        company.calculate("droits_enregistrement_constitution_societe", "2018")[0]
    ) == pytest.approx(10_000)

    cash = _company_at(2018, apport_capital_numeraires=1_000_000)
    assert (
        float(cash.calculate("droits_enregistrement_constitution_societe", "2018")[0])
        == 0
    )

    threshold = _company_at(
        2018,
        apport_capital_numeraires=300_000,
        apport_capital_non_exonere=200_000,
    )
    assert float(
        threshold.calculate("droits_enregistrement_constitution_societe", "2018")[0]
    ) == pytest.approx(1_000)
    above = _company_at(
        2018,
        apport_capital_numeraires=300_001,
        apport_capital_non_exonere=200_000,
    )
    assert float(
        above.calculate("droits_enregistrement_constitution_societe", "2018")[0]
    ) == pytest.approx(2_000)

    natural = _company_at(
        2018,
        apport_capital_non_exonere=1_000_000,
        motif_exoneration_enregistrement_societe="apport_nature_pur_simple",
    )
    assert (
        float(
            natural.calculate("droits_enregistrement_constitution_societe", "2018")[0]
        )
        == 0
    )

    hotel = _household_at(
        2018,
        type_acquisition_immobiliere="terrain_nu",
        valeur_bien_acquis=1_000_000,
        motif_exoneration_enregistrement="etablissement_hotelier_terrains",
    )
    assert float(hotel.calculate("droits_enregistrement", "2018")[0]) == 0


def test_2021_capital_rate_boundary_and_dated_exemption_gating():
    before = _company_at(2020, apport_capital_non_exonere=1_000_000)
    assert float(
        before.calculate("droits_enregistrement_constitution_societe", "2020")[0]
    ) == pytest.approx(10_000)
    after = _company_at(2021, apport_capital_non_exonere=1_000_000)
    assert float(
        after.calculate("droits_enregistrement_constitution_societe", "2021")[0]
    ) == pytest.approx(5_000)

    with pytest.raises(ValueError, match="Article 129 exemptions"):
        _company_at(
            2017,
            apport_capital_non_exonere=1_000_000,
            motif_exoneration_enregistrement_societe="apport_nature_pur_simple",
        ).calculate("droits_enregistrement_constitution_societe", "2017")
    with pytest.raises(ValueError, match="Article 129 exemptions"):
        _household_at(
            2017,
            type_acquisition_immobiliere="terrain_nu",
            valeur_bien_acquis=1_000_000,
            motif_exoneration_enregistrement="etablissement_hotelier_terrains",
        ).calculate("droits_enregistrement", "2017")
    with pytest.raises(ValueError, match="Article 129 exemptions"):
        _company_at(
            2020,
            apport_capital_non_exonere=1_000_000,
            motif_exoneration_enregistrement_societe="casablanca_finance_city",
        ).calculate("droits_enregistrement_constitution_societe", "2020")
    with pytest.raises(ValueError, match="Article 129 exemptions"):
        _household_at(
            2020,
            type_acquisition_immobiliere="terrain_nu",
            valeur_bien_acquis=1_000_000,
            motif_exoneration_enregistrement="etat_etranger_representation",
        ).calculate("droits_enregistrement", "2020")
    with pytest.raises(ValueError, match="Article 129 exemptions"):
        _company_at(
            2020,
            passif_apport_immeuble_bati=100_000,
            motif_exoneration_enregistrement_societe="passif_restructuration",
        ).calculate("droits_enregistrement_constitution_societe", "2020")

    legacy = _household_at(
        2021,
        type_acquisition_immobiliere="terrain_nu",
        valeur_bien_acquis=1_000_000,
        motif_exoneration_enregistrement="etat_etranger_representation",
    )
    assert float(legacy.calculate("droits_enregistrement", "2021")[0]) == 0
    cfc = _company_at(
        2021,
        apport_capital_non_exonere=1_000_000,
        motif_exoneration_enregistrement_societe="casablanca_finance_city",
    )
    assert (
        float(cfc.calculate("droits_enregistrement_constitution_societe", "2021")[0])
        == 0
    )


def test_share_premium_is_excluded_from_threshold_and_included_in_base():
    below_threshold = _company_at(
        2026,
        apport_capital_non_exonere=100_000,
        apport_capital_prime_emission=1_000_000,
    )
    assert float(
        below_threshold.calculate("droits_enregistrement_constitution_societe", "2026")[
            0
        ]
    ) == pytest.approx(1_000)

    above_threshold = _company_at(
        2026,
        apport_capital_non_exonere=600_000,
        apport_capital_prime_emission=1_000_000,
    )
    assert float(
        above_threshold.calculate("droits_enregistrement_constitution_societe", "2026")[
            0
        ]
    ) == pytest.approx(8_000)

    historical = _company_at(
        2017,
        apport_capital_non_exonere=600_000,
        apport_capital_prime_emission=1_000_000,
    )
    # 1.5 % of 1,600,000 DH (prime included in base; pre-2018 modelled choice).
    assert float(
        historical.calculate("droits_enregistrement_constitution_societe", "2017")[0]
    ) == pytest.approx(24_000)


def test_multiple_acquisitions_in_the_same_entity_year():
    household = _household_at(
        2026,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        type_acquisition_immobiliere_2="terrain_nu",
        valeur_bien_acquis_2=500_000,
    )
    assert float(household.calculate("droits_enregistrement", "2026")[0]) == (
        pytest.approx(65_000)
    )
    assert float(household.calculate("frais_conservation_fonciere", "2026")[0]) == (
        pytest.approx(22_700)
    )
    assert float(
        household.calculate("frais_acquisition_immobiliere_totaux", "2026")[0]
    ) == pytest.approx(87_700)

    company = _company_at(
        2018,
        type_acquisition_immobiliere_societe="immeuble_bati",
        valeur_bien_acquis_societe=1_000_000,
        type_acquisition_immobiliere_societe_2="terrain_nu",
        valeur_bien_acquis_societe_2=500_000,
    )
    assert float(company.calculate("droits_enregistrement_societe", "2018")[0]) == (
        pytest.approx(65_000)
    )
    assert float(
        company.calculate("frais_conservation_fonciere_societe", "2018")[0]
    ) == pytest.approx(22_700)

    exemption_only_on_first = _household_at(
        2018,
        type_acquisition_immobiliere="terrain_nu",
        valeur_bien_acquis=1_000_000,
        motif_exoneration_enregistrement="etablissement_hotelier_terrains",
        type_acquisition_immobiliere_2="terrain_nu",
        valeur_bien_acquis_2=1_000_000,
    )
    assert float(
        exemption_only_on_first.calculate("droits_enregistrement", "2018")[0]
    ) == pytest.approx(50_000)


def test_five_times_covered_area_limit_on_attached_land():
    over_limit = _household_at(
        2026,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        valeur_terrain_attache=200_000,
        superficie_couverte_batie=100,
        superficie_terrain_attache=1_000,
    )
    # 800,000 built at 4 % + 100,000 eligible land at 4 % + 100,000 excess at 5 %.
    assert float(over_limit.calculate("droits_enregistrement", "2026")[0]) == (
        pytest.approx(41_000)
    )

    within_limit = _household_at(
        2026,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        valeur_terrain_attache=200_000,
        superficie_couverte_batie=100,
        superficie_terrain_attache=400,
    )
    assert float(within_limit.calculate("droits_enregistrement", "2026")[0]) == (
        pytest.approx(40_000)
    )

    no_covered_area = _household_at(
        2026,
        type_acquisition_immobiliere="immeuble_bati",
        valeur_bien_acquis=1_000_000,
        valeur_terrain_attache=200_000,
        superficie_couverte_batie=0,
        superficie_terrain_attache=1_000,
    )
    assert float(no_covered_area.calculate("droits_enregistrement", "2026")[0]) == (
        pytest.approx(42_000)
    )


@pytest.mark.parametrize(
    ("year", "input_name", "expected"),
    [
        (2007, "passif_apport_immeuble_bati", 2_500),
        (2008, "passif_apport_biens_meubles", 3_000),
        (2018, "passif_apport_terrain_nu", 5_000),
        (2026, "passif_apport_fonds_commerce", 6_000),
    ],
)
def test_liabilities_affecting_capital_contributions(year, input_name, expected):
    company = _company_at(year, **{input_name: 100_000})
    assert float(
        company.calculate("droits_enregistrement_constitution_societe", str(year))[0]
    ) == pytest.approx(expected)


def test_liabilities_are_excluded_from_capital_base_and_taxed_as_mutation():
    company = _company_at(
        2018,
        apport_capital_non_exonere=1_000_000,
        passif_apport_immeuble_bati=200_000,
    )
    # 800,000 at 1 % capital duty + 200,000 at 4 % built-property duty.
    assert float(
        company.calculate("droits_enregistrement_constitution_societe", "2018")[0]
    ) == pytest.approx(16_000)


def test_liabilities_proportional_minimum_is_100():
    company = _company_at(2018, passif_apport_immeuble_bati=1_000)
    assert float(
        company.calculate("droits_enregistrement_constitution_societe", "2018")[0]
    ) == pytest.approx(100)
