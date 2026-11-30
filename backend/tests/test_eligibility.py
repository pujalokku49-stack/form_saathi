from backend.app.data import DEMO_SCHEMES
from backend.app.engines.eligibility import assess


def scheme(scheme_id):
    return next(item for item in DEMO_SCHEMES if item["id"] == scheme_id)


def test_pm_kisan_does_not_infer_eligibility_from_age_or_occupation():
    report = assess({"age": 45, "occupation": "farmer"}, scheme("pm-kisan"))

    assert report["summary"] == {
        "matched": 0,
        "not_matched": 0,
        "needs_verification": 2,
    }
    assert {item["status"] for item in report["requirements"]} == {"NEEDS VERIFICATION"}


def test_pmjay_requires_official_beneficiary_verification():
    report = assess({"age": 70, "residence": "Rural"}, scheme("pmjay"))

    assert report["summary"]["matched"] == 0
    assert report["summary"]["needs_verification"] == 2
    assert "not a guarantee" in report["disclaimer"]


def test_housing_residence_matches_but_income_and_house_status_need_verification():
    report = assess({"residence": "Urban", "annual_income": 500_000}, scheme("pmay-u"))

    assert report["summary"]["matched"] == 1
    assert report["summary"]["needs_verification"] == 2
    assert report["summary"]["not_matched"] == 0


def test_invalid_numeric_profile_value_needs_verification():
    report = assess({"annual_income": "not-a-number"}, {
        "id": "numeric-test",
        "eligibility": [
            {"id": "income", "label": "Income limit", "type": "maximum",
             "field": "annual_income", "value": "300000"}
        ],
    })

    assert report["summary"]["needs_verification"] == 1
