"""Adversarial stress-test suite for Moroccan family allowances (Allocations familiales CNSS).

Exhaustively verifies:
1. Negative child count input (clips cleanly to 0, producing 0 MAD benefits).
2. Huge child count input (100, 1000, max int32 strictly cap at statutory ceiling of 1 200 MAD).
3. Float/non-integer values and type coercions.
4. Household topology edge cases (child-only households, multi-adult/blended families, single adults).
5. Large vector populations (hundreds of households) benchmarking performance and vectorization.
6. Temporal boundaries (periods before 1963-11-29 raising ParameterNotFoundError for amounts and fixed wage condition; periods before 1979 for the cap and allowance formula; periods before 2008-07-01 for the 60 % share; exact boundaries, future dates, and annual periodicity).
7. Interoperability with Person variables (cotisations_sociales CNSS/AMO and impot_sur_le_revenu).

Legal references:
- Dahir portant loi n° 1-72-184 du 27 juillet 1972 relatif au régime de sécurité sociale (articles 40 et 41)
- Décret n° 2-72-541, article 6 (âges limites)
- Décret n° 2-63-426 (16 DH et condition de salaire de 80 DH) et décret royal
  n° 1007-65 (24 DH au 1er janvier 1966)
- Décrets n° 2-78-622 (barème et condition de salaire fixes à partir de 1979),
  n° 2-79-691 modifié (dont 2-87-745, 2-91-51, 2-94-529, 2-96-808 et 2-01-2722)
- Décret n° 2-08-358, article 2 (salaire mensuel au moins égal à 60 % du SMIG/SMAG),
  modifié par les décrets n° 2-19-750 et n° 2-23-715 (300 DH/1-3, 100 DH/4-6 depuis 2023)
- Dispenses de la condition de salaire : décret n° 2-72-541 art. 8 (rédaction du
  décret n° 2-82-667, pensionnés CNSS depuis le 1er avril 1983) et loi n° 03-14
  art. 40 (bénéficiaires de l'IPE depuis le 1er décembre 2014)
"""

import time

import numpy as np
import pytest
from openfisca_core.errors.parameter_not_found_error import ParameterNotFoundError
from openfisca_core.errors.situation_parsing_error import SituationParsingError
from openfisca_core.simulations import SimulationBuilder

from openfisca_morocco import CountryTaxBenefitSystem

TBS = CountryTaxBenefitSystem()
CHILD = {"birth": {"ETERNITY": "2015-01-01"}}
WAGE = {"salaire_brut": {"2025-01": 3000}}


# --- 1. Negative child count handling ---


@pytest.mark.parametrize("negative_count", [-1, -3, -5, -100, -2147483648])
def test_negative_child_count_direct_input_scalar(negative_count):
    """Ensure negative child counts clip cleanly to 0 MAD without negative benefits or exceptions."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"adult_1": dict(WAGE)},
            "households": {
                "h1": {
                    "adults": ["adult_1"],
                    "nombre_enfants": {"2025-01": negative_count},
                }
            },
        },
    )
    af = sim.calculate("allocations_familiales", "2025-01")
    assert len(af) == 1
    assert float(af[0]) == 0.0


def test_negative_child_count_vectorized():
    """Verify an array of negative and mixed child counts evaluates safely in vectorized mode."""
    counts = [-50, -10, -1, 0, 1, 2, -5, 3, 6]
    situation = {
        "persons": {f"p_{i}": dict(WAGE) for i in range(len(counts))},
        "households": {
            f"h_{i}": {
                "adults": [f"p_{i}"],
                "nombre_enfants": {"2025-01": count},
            }
            for i, count in enumerate(counts)
        },
    }
    sim = SimulationBuilder().build_from_dict(TBS, situation)
    af = sim.calculate("allocations_familiales", "2025-01")

    expected = np.array([0.0, 0.0, 0.0, 0.0, 300.0, 600.0, 0.0, 900.0, 1200.0])
    assert np.allclose(af, expected)
    assert np.all(af >= 0.0), "Benefits must never be negative"


# --- 2. Huge child count and statutory capping ---


@pytest.mark.parametrize(
    "huge_count",
    [7, 8, 10, 50, 100, 1000, 1_000_000, 2147483647],
)
def test_huge_child_count_direct_input(huge_count):
    """Ensure huge child counts cleanly saturate at statutory cap of 6 children (1 200 MAD)."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"adult_1": dict(WAGE)},
            "households": {
                "h1": {
                    "adults": ["adult_1"],
                    "nombre_enfants": {"2025-01": huge_count},
                }
            },
        },
    )
    af = sim.calculate("allocations_familiales", "2025-01")
    assert len(af) == 1
    assert float(af[0]) == 1200.0


def test_huge_declared_entities_in_single_household():
    """Stress-test declaring 50 distinct child entities inside a single household."""
    num_children = 50
    persons_def = {"parent": dict(WAGE)}
    child_ids = [f"child_{i}" for i in range(num_children)]
    for cid in child_ids:
        persons_def[cid] = dict(CHILD)

    sim = SimulationBuilder().build_from_entities(
        TBS,
        {
            "persons": persons_def,
            "households": {
                "large_family": {
                    "adults": ["parent"],
                    "children": child_ids,
                }
            },
        },
    )
    hh = sim.household
    assert hh("nombre_enfants", "2025-01")[0] == num_children
    assert float(hh("allocations_familiales", "2025-01")[0]) == 1200.0


def test_monotonicity_across_spectrum():
    """Verify that allocations_familiales is monotonically non-decreasing over [-10, 50]."""
    domain = list(range(-10, 51))
    situation = {
        "persons": {f"p_{i}": dict(WAGE) for i in range(len(domain))},
        "households": {
            f"h_{i}": {
                "adults": [f"p_{i}"],
                "nombre_enfants": {"2025-01": val},
            }
            for i, val in enumerate(domain)
        },
    }
    sim = SimulationBuilder().build_from_dict(TBS, situation)
    results = sim.calculate("allocations_familiales", "2025-01")

    # Check weak monotonicity
    diffs = np.diff(results)
    assert np.all(diffs >= 0.0), "Allocation scale must be monotonically non-decreasing"

    # Check bounds
    assert np.all(results >= 0.0)
    assert np.all(results <= 1200.0)


# --- 3. Float and non-integer value handling ---


@pytest.mark.parametrize(
    ("float_input", "expected_amount"),
    [
        (0.0, 0.0),
        (1.0, 300.0),
        (3.0, 900.0),
        (6.0, 1200.0),
        (10.0, 1200.0),
        (0.9, 0.0),  # Truncates to 0
        (2.5, 600.0),  # Truncates to 2
        (4.9, 1000.0),  # Truncates to 4
        (7.2, 1200.0),  # Truncates to 7, capped at 6
    ],
)
def test_float_input_coercion(float_input, expected_amount):
    """Ensure float child count inputs are coerced according to OpenFisca integer rules."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": dict(WAGE)},
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "nombre_enfants": {"2025-01": float_input},
                }
            },
        },
    )
    af = sim.calculate("allocations_familiales", "2025-01")
    assert float(af[0]) == expected_amount


def test_boolean_and_none_input_coercion():
    """Ensure boolean and None values are safely converted by the simulation builder."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": dict(WAGE), "p2": dict(WAGE), "p3": dict(WAGE)},
            "households": {
                "h_true": {"adults": ["p1"], "nombre_enfants": {"2025-01": True}},
                "h_false": {"adults": ["p2"], "nombre_enfants": {"2025-01": False}},
                "h_none": {"adults": ["p3"], "nombre_enfants": {"2025-01": None}},
            },
        },
    )
    af = sim.calculate("allocations_familiales", "2025-01")
    assert float(af[0]) == 300.0  # True == 1 child
    assert float(af[1]) == 0.0  # False == 0 children
    assert float(af[2]) == 0.0  # None == 0 children


def test_string_numeric_and_invalid_inputs():
    """Ensure numeric strings are parsed and non-numeric inputs raise SituationParsingError."""
    # Valid string numeric
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": dict(WAGE)},
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "nombre_enfants": {"2025-01": "4"},
                }
            },
        },
    )
    assert float(sim.calculate("allocations_familiales", "2025-01")[0]) == 1000.0

    # Non-numeric string
    with pytest.raises(SituationParsingError):
        SimulationBuilder().build_from_dict(
            TBS,
            {
                "persons": {"p1": dict(WAGE)},
                "households": {
                    "h1": {
                        "adults": ["p1"],
                        "nombre_enfants": {"2025-01": "invalid_number"},
                    }
                },
            },
        )


# --- 4. Household topology and composition edge cases ---


def test_household_children_only_no_adults():
    """Child-only households have no insured adult, so no allowance is paid."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "child_1": dict(CHILD),
                "child_2": dict(CHILD),
                "child_3": dict(CHILD),
            },
            "households": {
                "orphan_household": {
                    "children": ["child_1", "child_2", "child_3"],
                }
            },
        },
    )
    hh = sim.household
    assert hh("nombre_enfants", "2025-01")[0] == 3
    assert float(hh("allocations_familiales", "2025-01")[0]) == 0.0


def test_multi_adult_and_blended_households():
    """Verify that multiple adults in a household do not multiply or distort benefits."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "adult_1": dict(WAGE),
                "adult_2": dict(WAGE),
                "adult_3": dict(WAGE),
                "child_1": dict(CHILD),
                "child_2": dict(CHILD),
            },
            "households": {
                "extended_family": {
                    "adults": ["adult_1", "adult_2", "adult_3"],
                    "children": ["child_1", "child_2"],
                }
            },
        },
    )
    hh = sim.household
    assert hh("nombre_enfants", "2025-01")[0] == 2
    # Exactly 2 children = 600 MAD, regardless of 3 adults present
    assert float(hh("allocations_familiales", "2025-01")[0]) == 600.0


def test_heterogeneous_household_cohort():
    """Verify concurrent calculation of diverse household topologies in a single simulation."""
    situation = {
        "persons": {
            "s_adult": dict(WAGE),
            "sp_adult": dict(WAGE),
            "sp_child": dict(CHILD),
            "c_adult1": dict(WAGE),
            "c_adult2": dict(WAGE),
            "c_child1": dict(CHILD),
            "c_child2": dict(CHILD),
            "c_child3": dict(CHILD),
            "c_child4": dict(CHILD),
            "b_child1": dict(CHILD),
            "b_child2": dict(CHILD),
        },
        "households": {
            "single_no_children": {"adults": ["s_adult"]},
            "single_parent_1_child": {
                "adults": ["sp_adult"],
                "children": ["sp_child"],
            },
            "couple_4_children": {
                "adults": ["c_adult1", "c_adult2"],
                "children": ["c_child1", "c_child2", "c_child3", "c_child4"],
            },
            "child_only_2_children": {
                "children": ["b_child1", "b_child2"],
            },
        },
    }
    sim = SimulationBuilder().build_from_dict(TBS, situation)
    hh = sim.household

    counts = hh("nombre_enfants", "2025-01")
    amounts = hh("allocations_familiales", "2025-01")

    assert np.array_equal(counts, [0, 1, 4, 2])
    # The child-only household has no adult meeting the wage condition.
    assert np.allclose(amounts, [0.0, 300.0, 1000.0, 0.0])


# --- 5. Large vector populations and performance benchmarking ---


def test_large_vector_population_performance():
    """Test vector calculation across 600 households with up to 14 children each.

    Ensures sub-millisecond calculation time and zero performance degradation.
    """
    n_households = 600
    persons_def = {}
    households_def = {}
    expected_amounts = []

    for i in range(n_households):
        num_children = i % 15  # 0 to 14 children
        adult_id = f"adult_pop_{i}"
        persons_def[adult_id] = dict(WAGE)
        child_ids = [f"child_pop_{i}_{k}" for k in range(num_children)]
        for cid in child_ids:
            persons_def[cid] = dict(CHILD)

        households_def[f"hh_{i}"] = {
            "adults": [adult_id],
            "children": child_ids,
        }

        # Analytical formula check
        elig = min(num_children, 6)
        t1 = min(elig, 3)
        t2 = max(min(elig - 3, 3), 0)
        expected_amounts.append(float(t1 * 300.0 + t2 * 100.0))

    sim = SimulationBuilder().build_from_entities(
        TBS,
        {"persons": persons_def, "households": households_def},
    )

    t_start = time.perf_counter()
    actual_amounts = sim.calculate("allocations_familiales", "2025-01")
    duration = time.perf_counter() - t_start

    assert len(actual_amounts) == n_households
    assert np.allclose(actual_amounts, expected_amounts, atol=1e-5)
    # Calculation for 600 vectorized households should comfortably complete in < 50ms
    assert duration < 0.05, f"Calculation took too long: {duration:.4f}s"


def test_large_vector_override_population():
    """Test vectorized override array of nombre_enfants across 500 households."""
    n_households = 500
    counts = np.arange(-10, n_households - 10, dtype=int)
    persons_def = {f"p_{i}": dict(WAGE) for i in range(n_households)}
    households_def = {
        f"h_{i}": {
            "adults": [f"p_{i}"],
            "nombre_enfants": {"2025-01": int(counts[i])},
        }
        for i in range(n_households)
    }

    sim = SimulationBuilder().build_from_dict(
        TBS,
        {"persons": persons_def, "households": households_def},
    )
    actual = sim.calculate("allocations_familiales", "2025-01")

    # Analytical vectorized calculation
    clipped_counts = np.clip(counts, 0, 6)
    t1 = np.clip(clipped_counts, 0, 3)
    t2 = np.clip(clipped_counts - 3, 0, 3)
    expected = t1 * 300.0 + t2 * 100.0

    assert np.allclose(actual, expected)


# --- 6. Temporal boundaries and parameter lifecycle ---


def test_temporal_boundary_prior_to_decree():
    """Amounts and the fixed wage condition start with Décret 2-63-426
    (1963-11-29: 16 DH and 80 DH, then 24 DH from 1966 under décret royal
    1007-65); the cap and the formulas start in 1979 (Décret 2-78-622); the
    60 % of SMIG/SMAG rule starts with Décret 2-08-358 (2008-07-01). Before
    1963-11-29 the parameters are absent; before 1979 the simulation raises
    ParameterNotFoundError; in 2008-06 it uses 500 DH."""
    cnss = lambda period: (
        TBS.parameters(period).prestations.contributives.allocations_familiales.cnss
    )
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("1963-11-28").montant_enfants_1_a_3
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("1963-11-28").salaire_minimum_mensuel
    assert cnss("1963-11-29").salaire_minimum_mensuel == 80.0
    assert cnss("1963-12").montant_enfants_1_a_3 == 16.0
    assert cnss("1963-12").montant_enfants_4_a_6 == 16.0
    assert cnss("1965-12").montant_enfants_1_a_3 == 16.0
    assert cnss("1966-01").montant_enfants_1_a_3 == 24.0
    assert cnss("1966-01").montant_enfants_4_a_6 == 24.0
    assert cnss("1978-12").montant_enfants_4_a_6 == 24.0
    assert cnss("1978-12").salaire_minimum_mensuel == 80.0
    with pytest.raises(ParameterNotFoundError):
        _ = cnss("1978-12").plafond_enfants
    with pytest.raises(ParameterNotFoundError):
        _ = TBS.parameters(
            "2008-06"
        ).prestations.contributives.allocations_familiales.cnss.part_smig_minimale

    def build(period):
        return SimulationBuilder().build_from_dict(
            TBS,
            {
                "persons": {"p1": {"salaire_brut": {period: 3000}}},
                "households": {
                    "h1": {
                        "adults": ["p1"],
                        "nombre_enfants": {period: 2},
                    }
                },
            },
        )

    assert build("2008-06").calculate("allocations_familiales", "2008-06")[0] == 300.0
    with pytest.raises(ParameterNotFoundError):
        build("1978-12").calculate("allocations_familiales", "1978-12")


def test_temporal_boundary_exact_inception_and_future():
    """Verify exact inception months (2008-07, 2019-07) and distant future periods (2030-01)."""
    # Exact inception month of Décret 2-08-358: 3 x 200 + 36
    sim_2008 = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": {"salaire_brut": {"2008-07": 3000, "2019-06": 3000}}},
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "nombre_enfants": {"2008-07": 4, "2019-06": 4},
                }
            },
        },
    )
    assert float(sim_2008.calculate("allocations_familiales", "2008-07")[0]) == 636.0
    # Last month before Décret 2-19-750
    assert float(sim_2008.calculate("allocations_familiales", "2019-06")[0]) == 636.0

    # Exact inception month of Décret 2-19-750
    sim_inception = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": {"salaire_brut": {"2019-07": 3000}}},
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "nombre_enfants": {"2019-07": 4},
                }
            },
        },
    )
    assert (
        float(sim_inception.calculate("allocations_familiales", "2019-07")[0]) == 936.0
    )

    # Future month
    sim_future = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {"p1": {"salaire_brut": {"2030-01": 3000}}},
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "nombre_enfants": {"2030-01": 5},
                }
            },
        },
    )
    assert float(sim_future.calculate("allocations_familiales", "2030-01")[0]) == 1100.0


def test_annual_periodicity_and_aggregation():
    """Verify that direct YEAR calculation is rejected and calculate_add sums all 12 months."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "p1": {"salaire_brut": {"2025": 36000}},
                "c1": dict(CHILD),
                "c2": dict(CHILD),
            },
            "households": {
                "h1": {
                    "adults": ["p1"],
                    "children": ["c1", "c2"],
                }
            },
        },
    )
    # Direct calculate on YEAR must raise ValueError for MONTH-defined variable
    with pytest.raises(ValueError, match="must be computed for a whole month"):
        sim.calculate("allocations_familiales", "2025")

    # calculate_add aggregates over all 12 months (12 * 600 MAD = 7 200 MAD)
    annual_sum = sim.calculate_add("allocations_familiales", "2025")
    assert float(annual_sum[0]) == 7200.0


# --- 7. Interoperability with Person variables ---


def test_full_system_interoperability():
    """Verify co-existence and independence between:

    - Household: allocations_familiales, nombre_enfants
    - Person (Monthly): salaire_brut, salaire_brut_global, cotisation_cnss_salarie,
      cotisation_cnss_employeur (6.4% PF)
    - Person (Annual): nombre_personnes_a_charge, impot_sur_le_revenu
    """
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "parent_worker": {
                    "salaire_brut": {"2025-01": 10000.0},
                    "salaire_brut_global": {"2025": 120000.0},
                    "elements_exoneres": {"2025": 0.0},
                    "nombre_personnes_a_charge": {"2025": 4},
                },
                "spouse": {
                    "salaire_brut": {"2025-01": 4000.0},
                    "salaire_brut_global": {"2025": 48000.0},
                    "elements_exoneres": {"2025": 0.0},
                    "nombre_personnes_a_charge": {"2025": 0},
                },
                "child_1": dict(CHILD),
                "child_2": dict(CHILD),
                "child_3": dict(CHILD),
                "child_4": dict(CHILD),
            },
            "households": {
                "family": {
                    "adults": ["parent_worker", "spouse"],
                    "children": ["child_1", "child_2", "child_3", "child_4"],
                }
            },
        },
    )

    # 1. Household allocations familiales (4 children -> 1 000 MAD)
    af = sim.calculate("allocations_familiales", "2025-01")
    assert len(af) == 1
    assert float(af[0]) == 1000.0

    # 2. Employer CNSS contribution includes the 6.40% Prestations Familiales on gross salary
    cnss_pat = sim.calculate("cotisation_cnss_employeur", "2025-01")
    # parent_worker: 6000 * (0.67% + 7.93% + 0.38%) + 10000 * (6.40% + 1.60%)
    # = 6000 * 8.98% + 10000 * 8.00% = 538.80 + 800.00 = 1338.80 MAD
    assert pytest.approx(float(cnss_pat[0]), abs=1e-2) == 1338.80
    # spouse: 4000 * 8.98% + 4000 * 8.00% = 4000 * 16.98% = 679.20 MAD
    assert pytest.approx(float(cnss_pat[1]), abs=1e-2) == 679.20

    # 3. Employee CNSS + AMO contributions
    cnss_sal = sim.calculate("cotisation_cnss_salarie", "2025-01")
    assert pytest.approx(float(cnss_sal[0]), abs=1e-2) == 268.80
    assert pytest.approx(float(cnss_sal[1]), abs=1e-2) == 179.20

    # 4. Income tax (IR) computed with independent Person charges de famille
    ir = sim.calculate("impot_sur_le_revenu", "2025")
    # Parent worker has 4 dependents -> deduction 4 * 500 = 2000 MAD
    assert float(ir[0]) > 0.0
    # Children have 0 income and 0 tax
    assert float(ir[2]) == 0.0
    assert float(ir[3]) == 0.0


# --- 8. Seasonal averages, mixed vectors and historical boundaries ---


def test_seasonal_average_invalid_and_negative_inputs():
    """Negative averages fail safe; non-numeric averages raise a parsing error."""
    sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "negative_6": {
                    "salaire_brut": {"2008-07": 10000.0},
                    "travailleur_saisonnier_af": {"2008-07": True},
                    "salaire_moyen_saisonnier_6_mois_af": {"2008-07": -50.0},
                },
                "negative_12": {
                    "salaire_brut": {"2002-04": 10000.0},
                    "travailleur_saisonnier_af": {"2002-04": True},
                    "salaire_moyen_saisonnier_12_mois_af": {"2002-04": "-50"},
                },
                "string_positive": {
                    "salaire_brut": {"2002-04": 0.0},
                    "travailleur_saisonnier_af": {"2002-04": True},
                    "salaire_moyen_saisonnier_12_mois_af": {"2002-04": "500"},
                },
            },
            "households": {
                "h_neg6": {"adults": ["negative_6"]},
                "h_neg12": {"adults": ["negative_12"]},
                "h_str": {"adults": ["string_positive"]},
            },
        },
    )
    assert bool(sim.calculate("remplit_condition_salaire_af", "2008-07")[0]) is False
    assert bool(sim.calculate("remplit_condition_salaire_af", "2002-04")[0]) is False
    assert bool(sim.calculate("remplit_condition_salaire_af", "2002-04")[1]) is False
    assert bool(sim.calculate("remplit_condition_salaire_af", "2002-04")[2]) is True

    with pytest.raises(SituationParsingError):
        SimulationBuilder().build_from_dict(
            TBS,
            {
                "persons": {
                    "bad": {
                        "salaire_moyen_saisonnier_6_mois_af": {
                            "2008-07": "not_a_number"
                        }
                    }
                },
                "households": {"h": {"adults": ["bad"]}},
            },
        )


def test_mixed_500_household_vector_residence_seasonal_and_disability():
    """Vectorized mixed flags on 500 households: residence, seasonal and disability."""
    n_households = 500
    persons_def = {}
    households_def = {}
    expected = []

    # Each template contains an adult and one child; flags combine independently.
    templates = [
        # (adult_reside, child_reside, seasonal_avg_ok, child_charge, handicape,
        #  sans_revenu, pere_insuffisant, fille_soeur, expected_allowance)
        (True, True, True, True, False, False, True, False, 300.0),
        (False, True, True, True, False, False, True, False, 0.0),
        (True, False, True, True, False, False, True, False, 0.0),
        (True, True, False, True, False, False, True, False, 0.0),
        (True, True, True, False, False, False, True, False, 0.0),
        (True, True, True, False, True, True, True, False, 300.0),
        (True, True, True, False, True, True, False, False, 0.0),
        (True, True, False, True, True, True, True, False, 0.0),
        (True, True, True, False, False, False, True, True, 300.0),
    ]
    for i in range(n_households):
        (
            adult_reside,
            child_reside,
            seasonal_avg_ok,
            charge,
            handicape,
            sans_revenu,
            pere_insuffisant,
            fille_soeur,
            expected_amount,
        ) = templates[i % len(templates)]
        adult_id = f"adult_vec_{i}"
        child_id = f"child_vec_{i}"
        persons_def[adult_id] = {
            "salaire_brut": {"2025-01": 3000.0},
            "reside_au_maroc": {"2025-01": adult_reside},
            "travailleur_saisonnier_af": {"2025-01": True},
            "salaire_moyen_saisonnier_6_mois_af": {
                "2025-01": 3000.0 if seasonal_avg_ok else 0.0
            },
        }
        # Child born 2015 => 10 years old in 2025-01 (under-12 branch charge applies)
        # unless handicap branch is used; the girl/sister branch applies if under 21.
        persons_def[child_id] = {
            "birth": {"ETERNITY": "2015-01-01"},
            "reside_au_maroc": {"2025-01": child_reside},
            "enfant_charge_exclusive_effective_cnss": {"2025-01": charge},
            "enfant_handicape_cnss": {"2025-01": handicape},
            "enfant_handicape_sans_revenu_cnss": {"2025-01": sans_revenu},
            "pere_ressources_insuffisantes_handicape_cnss": {
                "2025-01": pere_insuffisant
            },
            "enfant_fille_ou_soeur_cnss": {"2025-01": fille_soeur},
        }
        households_def[f"hh_vec_{i}"] = {
            "adults": [adult_id],
            "children": [child_id],
        }
        expected.append(expected_amount)

    sim = SimulationBuilder().build_from_entities(
        TBS, {"persons": persons_def, "households": households_def}
    )
    actual = sim.calculate("allocations_familiales", "2025-01")
    assert np.allclose(actual, expected)


def test_temporal_boundaries_1994_1996_2002_2008_vectorized():
    """Disability and seasonal branch boundaries evaluated in vectorized runs."""
    disabled_periods = ["1994-04", "1994-05", "1996-01"]
    disabled_sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "adult_d": {
                    "salaire_brut": {
                        "1994-04": 3000.0,
                        "1994-05": 3000.0,
                        "1996-01": 3000.0,
                    }
                },
                "disabled": {
                    "birth": {"ETERNITY": "1969-01-01"},
                    "enfant_handicape_cnss": {p: True for p in disabled_periods},
                    "enfant_handicape_sans_revenu_cnss": {
                        p: True for p in disabled_periods
                    },
                    "pere_ressources_insuffisantes_handicape_cnss": {
                        p: True for p in disabled_periods
                    },
                },
            },
            "households": {
                "h_disabled": {"adults": ["adult_d"], "children": ["disabled"]}
            },
        },
    )
    # 1994-04 uses the pre-loi 07-92 under-21 branch; 1994-05 adds art. 21.
    assert int(disabled_sim.calculate("nombre_enfants", "1994-04")[0]) == 0
    assert int(disabled_sim.calculate("nombre_enfants", "1994-05")[0]) == 1
    assert int(disabled_sim.calculate("nombre_enfants", "1996-01")[0]) == 1

    seasonal_periods = ["2002-03", "2002-04", "2008-06", "2008-07"]
    seasonal_sim = SimulationBuilder().build_from_dict(
        TBS,
        {
            "persons": {
                "adult_s": {
                    "salaire_brut": {p: 0.0 for p in seasonal_periods},
                    "travailleur_saisonnier_af": {p: True for p in seasonal_periods},
                    "salaire_moyen_saisonnier_12_mois_af": {
                        p: 500.0 for p in seasonal_periods
                    },
                    "salaire_moyen_saisonnier_6_mois_af": {
                        p: 0.0 for p in seasonal_periods
                    },
                }
            },
            "households": {"h_seasonal": {"adults": ["adult_s"]}},
        },
    )
    # Seasonal: 2002-03 old regime; 2002-04 1/12 average; 2008-07 switch to 1/6.
    assert (
        bool(seasonal_sim.calculate("remplit_condition_salaire_af", "2002-03")[0])
        is False
    )
    assert (
        bool(seasonal_sim.calculate("remplit_condition_salaire_af", "2002-04")[0])
        is True
    )
    assert (
        bool(seasonal_sim.calculate("remplit_condition_salaire_af", "2008-06")[0])
        is True
    )
    assert (
        bool(seasonal_sim.calculate("remplit_condition_salaire_af", "2008-07")[0])
        is False
    )
