import requests

BASE_URL = "http://localhost:8000"


def test_health():
    response = requests.get(f"{BASE_URL}/health")

    if response.status_code != 200:
        print("Health check failed:", response.text)
        assert False

    print("Health check passed")
    return True


def test_analyze():

    case = {
        "case_id": "001",
        "case_text": (
            "35-year-old pregnant woman at 33 weeks gestation "
            "with severe headache, blurred vision, swelling of feet. "
            "Blood pressure is 168/112 mmHg. "
            "Urine dipstick shows +3 proteinuria. "
            "Known chronic hypertension before pregnancy. "
            "Reduced fetal movement for 24 hours."
        )
    }

    response = requests.post(
        f"{BASE_URL}/analyze",
        json=case
    )

    # ============================================================
    # ERROR HANDLING
    # ============================================================
    if response.status_code != 200:
        print("\n❌ API FAILED ❌")
        print("Status:", response.status_code)
        print("Response:", response.text)
        assert False

    result = response.json()

    # ============================================================
    # DIAGNOSES OUTPUT
    # ============================================================
    diagnoses = result.get("diagnoses", [])

    print("\n================ DIAGNOSES (PRIORITY ORDER) ================\n")

    for i, d in enumerate(diagnoses, 1):
        print(f"{i}. Condition/Diagnosis: {d.get('condition')}")
        print(f"   Confidence: {d.get('confidence')}")

        evidence = d.get("supporting_evidence", [])
        if evidence:
            print("   Explanation + Source:")
            for e in evidence:
                print(f"   - {e}")

        print()

    # ============================================================
    # GUIDELINES SOURCES
    # ============================================================
    print("\n================ GUIDELINES (RAG CONTEXT) ================\n")

    for s in result.get("guideline_sources", []):
        print(f"- {s.get('source')} | {s.get('section')}")

    return True


if __name__ == "__main__":
    print("Testing API...\n")

    test_health()
    test_analyze()

    print("\nAll tests passed!")