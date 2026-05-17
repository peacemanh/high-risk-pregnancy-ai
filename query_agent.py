import requests
import json
import sys

BASE_URL = "http://localhost:8000"

def query_patient_case(case_data):
    """Send a patient case to the AI agent and print response"""
    
    print("\n" + "=" * 70)
    print("🤖 QUERYING AI AGENT")
    print("=" * 70)
    
    response = requests.post(f"{BASE_URL}/analyze", json=case_data, timeout=60)
    
    if response.status_code == 200:
        result = response.json()
        
        print(f"\n✅ Analysis Complete")
        print(f"📋 Case ID: {result.get('case_id')}")
        
        print(f"\n🔍 Diagnoses:")
        for diag in result.get('diagnoses', []):
            confidence_icon = {
                "High": "🟢",
                "Moderate": "🟡",
                "Low": "🔴"
            }.get(diag.get('confidence'), "⚪")
            print(f"   {confidence_icon} {diag.get('condition')} ({diag.get('confidence')})")
        
        print(f"\n📖 Explanation:")
        print(f"   {result.get('summary_explanation', '')[:300]}...")
        
        print(f"\n📚 Sources: {', '.join([s.get('source') for s in result.get('guideline_sources', [])])}")
        
        return result
    else:
        print(f"❌ Error: {response.status_code}")
        return None

# Test cases
test_cases = [
    {
        "case_id": "HYPERTENSION_001",
        "demographics": {"age": 34, "gestational_weeks": 32},
        "vital_signs": {"blood_pressure_systolic": 165, "blood_pressure_diastolic": 105},
        "symptoms": ["severe headache", "visual disturbances"],
        "lab_results": {"platelets": 95000, "proteinuria": "+3"},
        "medical_history": ["chronic hypertension"]
    },
    {
        "case_id": "GDM_001",
        "demographics": {"age": 28, "gestational_weeks": 26},
        "symptoms": ["increased thirst", "frequent urination"],
        "lab_results": {"glucose": 185},
        "medical_history": ["obesity", "family history of diabetes"],
        "additional_notes": "GDM screening at 26 weeks"
    }
]

if __name__ == "__main__":
    print("High-Risk Pregnancy AI Agent - Query Tool")
    print("=" * 70)
    
    for case in test_cases:
        query_patient_case(case)
        print("\n" + "-" * 70)
    
    # Allow custom query from command line
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        print("\n📝 Interactive Mode")
        print("Enter a patient case description (or 'quit' to exit):")
        while True:
            text = input("\n> ")
            if text.lower() == 'quit':
                break
            # Simple case from text
            case = {
                "case_id": "INTERACTIVE",
                "demographics": {"age": 30, "gestational_weeks": 28},
                "additional_notes": text
            }
            query_patient_case(case)
