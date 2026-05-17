import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def show_detailed_response():
    case = {
        "case_id": "HRP001",
        "demographics": {
            "age": 34,
            "gestational_weeks": 32,
            "parity": "G2P1"
        },
        "vital_signs": {
            "blood_pressure_systolic": 165,
            "blood_pressure_diastolic": 105
        },
        "symptoms": ["severe headache", "visual disturbances", "epigastric pain"],
        "lab_results": {
            "platelets": 95000,
            "proteinuria": "+3",
            "hemoglobin": 11.5,
            "liver_enzymes": {"AST": 120, "ALT": 110}
        },
        "medical_history": ["chronic hypertension"],
        "medications": ["labetalol 200mg BID"],
        "additional_notes": "Patient presents with worsening symptoms over 2 days"
    }
    
    print("=" * 80)
    print("📋 PATIENT CASE SUBMITTED TO AI AGENT")
    print("=" * 80)
    print(json.dumps(case, indent=2, default=str))
    
    print("\n" + "=" * 80)
    print("🤖 AI AGENT IS ANALYZING...")
    print("=" * 80)
    
    try:
        response = requests.post(f"{BASE_URL}/analyze", json=case, timeout=60)
        
        if response.status_code == 200:
            result = response.json()
            
            print("\n" + "=" * 80)
            print("📊 AI AGENT RESPONSE")
            print("=" * 80)
            
            # Case Info
            print(f"\n🔖 Case ID: {result.get('case_id')}")
            print(f"⏰ Analysis Time: {result.get('timestamp')}")
            
            # Diagnoses
            print(f"\n🏥 DIAGNOSES ({len(result.get('diagnoses', []))} found):")
            print("-" * 60)
            for i, diag in enumerate(result.get('diagnoses', []), 1):
                print(f"\n{i}. {diag.get('condition', 'N/A')}")
                print(f"   Confidence: {diag.get('confidence', 'N/A')}")
                if diag.get('supporting_evidence'):
                    print(f"   Supporting Evidence:")
                    for evidence in diag.get('supporting_evidence', []):
                        print(f"     • {evidence}")
            
            # Explanation
            print(f"\n📝 CLINICAL EXPLANATION:")
            print("-" * 60)
            explanation = result.get('summary_explanation', 'N/A')
            # Wrap text for better display
            import textwrap
            print(textwrap.fill(explanation, width=70))
            
            # Guideline Sources
            print(f"\n📚 GUIDELINE SOURCES CONSULTED:")
            print("-" * 60)
            for source in result.get('guideline_sources', []):
                print(f"\n• Source: {source.get('source', 'N/A')}")
                print(f"  Section: {source.get('section', 'N/A')}")
                print(f"  Relevance Score: {source.get('relevance_score', 0):.3f}")
                if source.get('excerpt'):
                    excerpt = source.get('excerpt', '')[:200]
                    print(f"  Excerpt: {excerpt}...")
            
            # Disclaimer
            print(f"\n⚠️  {result.get('disclaimer', 'N/A')}")
            
            # Save response to file
            output_file = f"response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, 'w') as f:
                json.dump(result, f, indent=2, default=str)
            print(f"\n💾 Full response saved to: {output_file}")
            
        else:
            print(f"❌ Error: {response.status_code}")
            print(response.text)
            
    except requests.exceptions.Timeout:
        print("❌ Request timed out after 60 seconds")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    show_detailed_response()
