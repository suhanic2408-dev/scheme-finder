"""15 sample people with the schemes we expect them to be eligible for.

Expected answers were worked out by hand from the official rules (see data/schemes.json),
not by running the code. Each profile is tested three ways:
  1. the rules engine directly
  2. the agent through LangGraph
  3. the agent through the plain-Python fallback graph
"""

import pytest

from scheme_finder.agent import run_with_answers
from scheme_finder.profile import FIELDS
from scheme_finder.rules import eligible_ids, evaluate_all
from scheme_finder.schemes import load_schemes

PROFILES = [
    ("young_farmer",
     dict(age=30, gender="male", occupation="farmer", category="obc", area="rural", owns_farmland=True,
          is_income_tax_payer=False, is_govt_employee=False, has_bank_account=True, poor_household=True,
          has_lpg_connection=True, has_girl_child_under_10=False, wants_to_start_business=False),
     {"pm_kisan", "atal_pension"}),
    ("poor_rural_woman_worker",
     dict(age=32, gender="female", occupation="unorganised_worker", category="general", area="rural",
          monthly_income=6000, has_epf_nps_esic=False, is_income_tax_payer=False, has_bank_account=True,
          poor_household=True, has_lpg_connection=False, has_girl_child_under_10=True, wants_to_start_business=False),
     {"atal_pension", "pm_sym", "pm_ujjwala", "sukanya_samriddhi"}),
    ("senior_72",
     dict(age=72, gender="male", occupation="other", category="general", area="urban", has_bank_account=True,
          is_income_tax_payer=True, owns_pucca_house=True, annual_family_income=600000,
          has_girl_child_under_10=False, wants_to_start_business=False),
     {"ayushman_senior"}),
    ("sc_student_unbanked",
     dict(age=19, gender="female", occupation="student", category="sc", passed_class_10=True,
          annual_family_income=200000, has_bank_account=False, area="urban", owns_pucca_house=True,
          poor_household=True, has_lpg_connection=True, has_girl_child_under_10=False, wants_to_start_business=False),
     {"post_matric_sc", "jan_dhan"}),
    ("sc_student_above_income_limit",
     dict(age=19, gender="male", occupation="student", category="sc", passed_class_10=True,
          annual_family_income=400000, has_bank_account=True, is_income_tax_payer=False, area="urban",
          owns_pucca_house=True, has_girl_child_under_10=False, wants_to_start_business=False),
     {"atal_pension"}),
    ("woman_entrepreneur_taxpayer",
     dict(age=35, gender="female", occupation="business", category="general", wants_to_start_business=True,
          is_loan_defaulter=False, has_bank_account=True, is_income_tax_payer=True, area="urban",
          annual_family_income=1200000, owns_pucca_house=True, has_lpg_connection=True, poor_household=False,
          has_girl_child_under_10=False),
     {"stand_up_india"}),
    ("st_man_new_business",
     dict(age=28, gender="male", occupation="unemployed", category="st", wants_to_start_business=True,
          is_loan_defaulter=False, has_bank_account=True, is_income_tax_payer=False, area="urban",
          annual_family_income=500000, owns_pucca_house=False, has_girl_child_under_10=False),
     {"stand_up_india", "atal_pension", "pmay_urban"}),
    ("general_man_new_business",
     dict(age=28, gender="male", occupation="business", category="general", wants_to_start_business=True,
          is_loan_defaulter=False, has_bank_account=True, is_income_tax_payer=False, area="urban",
          annual_family_income=1000000, owns_pucca_house=False, has_girl_child_under_10=False),
     {"atal_pension"}),
    ("woman_loan_defaulter_age_40",
     dict(age=40, gender="female", occupation="other", category="obc", wants_to_start_business=True,
          is_loan_defaulter=True, has_bank_account=True, is_income_tax_payer=False, area="rural",
          poor_household=False, has_lpg_connection=True, has_girl_child_under_10=False),
     {"atal_pension"}),
    ("salaried_41_city_dad",
     dict(age=41, gender="male", occupation="salaried", category="general", has_bank_account=True,
          is_income_tax_payer=True, area="urban", annual_family_income=800000, owns_pucca_house=False,
          has_epf_nps_esic=True, has_girl_child_under_10=True, wants_to_start_business=False),
     {"pmay_urban", "sukanya_samriddhi"}),
    ("unbanked_labourer",
     dict(age=25, gender="male", occupation="unorganised_worker", category="general", monthly_income=9000,
          has_epf_nps_esic=False, is_income_tax_payer=False, has_bank_account=False, area="rural",
          has_girl_child_under_10=False, wants_to_start_business=False),
     {"pm_sym", "jan_dhan"}),
    ("worker_above_income_limit",
     dict(age=30, gender="female", occupation="unorganised_worker", category="general", monthly_income=20000,
          has_epf_nps_esic=False, is_income_tax_payer=False, has_bank_account=True, area="urban",
          annual_family_income=240000, owns_pucca_house=False, poor_household=False, has_lpg_connection=True,
          has_girl_child_under_10=False, wants_to_start_business=False),
     {"atal_pension", "pmay_urban"}),
    ("farmer_with_govt_employee_in_family",
     dict(age=50, gender="male", occupation="farmer", category="general", owns_farmland=True,
          is_govt_employee=True, is_income_tax_payer=False, has_bank_account=True, area="rural",
          has_girl_child_under_10=False, wants_to_start_business=False),
     set()),
    ("farmer_taxpayer_with_young_daughter",
     dict(age=45, gender="male", occupation="farmer", category="obc", owns_farmland=True,
          is_govt_employee=False, is_income_tax_payer=True, has_bank_account=True, area="rural",
          has_girl_child_under_10=True, wants_to_start_business=False),
     {"sukanya_samriddhi"}),
    ("landless_farm_worker",
     dict(age=38, gender="male", occupation="farmer", category="sc", owns_farmland=False,
          is_income_tax_payer=False, has_bank_account=True, area="rural",
          has_girl_child_under_10=False, wants_to_start_business=False),
     {"atal_pension"}),
]

IDS = [p[0] for p in PROFILES]


def test_there_are_15_profiles():
    assert len(PROFILES) == 15


@pytest.mark.parametrize("name,profile,expected", PROFILES, ids=IDS)
def test_rules_engine(name, profile, expected):
    results = evaluate_all(load_schemes(), profile)
    assert set(eligible_ids(results)) == expected


@pytest.mark.parametrize("use_langgraph", [True, False], ids=["langgraph", "fallback"])
@pytest.mark.parametrize("name,profile,expected", PROFILES, ids=IDS)
def test_agent_conversation(name, profile, expected, use_langgraph):
    if use_langgraph:
        pytest.importorskip("langgraph")
    state = run_with_answers(profile, use_langgraph=use_langgraph)
    assert state["done"]
    assert set(eligible_ids(state["results"])) == expected
    # The agent should not need to ask every possible question
    assert len(state["asked"]) < len(FIELDS)
