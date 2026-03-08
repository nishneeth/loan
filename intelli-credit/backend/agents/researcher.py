import os
import requests
from utils import pdf_reader
from dotenv import load_dotenv

load_dotenv()
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
CLAUDE_SYSTEM_CONTEXT = pdf_reader.CLAUDE_SYSTEM_CONTEXT

def run_research(company_name, promoter_name, sector):
    tavily_searches = [
        f"{company_name} news 2024 2025",
        f"{promoter_name} controversy legal",
        f"{company_name} court case litigation Kerala",
        f"{sector} India RBI regulation 2024",
        f"{company_name} financial results credit rating"
    ]
    all_results = []
    tavily_failed = False
    print(f"Loaded Tavily API key: {TAVILY_API_KEY}")
    try:
        for query in tavily_searches:
            try:
                response = requests.post(
                    "https://api.tavily.com/search",
                    json={"query": query, "max_results": 5},
                    headers={"Authorization": f"Bearer {TAVILY_API_KEY}"},
                    timeout=30
                )
                response.raise_for_status()
                results = response.json().get('results', [])
                for r in results:
                    all_results.append({
                        'title': r.get('title', ''),
                        'url': r.get('url', ''),
                        'snippet': r.get('content', '')
                    })
            except Exception as e:
                print(f"Tavily search failed for '{query}': {e}")
                tavily_failed = True
    except Exception as e:
        print(f"Tavily API error: {e}")
        tavily_failed = True
    # Send all results to Claude
    prompt = (
        f"{CLAUDE_SYSTEM_CONTEXT}\n"
        f"You are an Indian credit risk analyst. Analyze these web research results about {company_name}. "
        "Identify:\n"
        "1. Any negative news about promoters or company\n"
        "2. Regulatory issues or government disputes\n"
        "3. Litigation or legal problems\n"
        "4. Sector headwinds affecting the business\n"
        "5. Any positive developments\n"
        "Return JSON:\n"
        "{\n"
        "  negative_findings: list of strings,\n"
        "  positive_findings: list of strings,\n"
        "  litigation_risk: 'HIGH'/'MEDIUM'/'LOW'/'UNKNOWN',\n"
        "  promoter_risk: 'HIGH'/'MEDIUM'/'LOW'/'UNKNOWN',\n"
        "  sector_outlook: 'POSITIVE'/'NEUTRAL'/'NEGATIVE',\n"
        "  research_summary: string paragraph\n"
        "  risk_flag: string\n"
        "}"
    )
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "model": "claude-sonnet-4-20250514",
        "max_tokens": 2048,
        "system": CLAUDE_SYSTEM_CONTEXT,
        "messages": [
            {"role": "user", "content": prompt + "\n" + str(all_results)[:8000]}
        ]
    }
    try:
        response = requests.post(
            "https://api.anthropic.com/v1/messages", json=data, headers=headers, timeout=60
        )
        response.raise_for_status()
        result = response.json()
        completion = result.get("content", "")
        try:
            completion = completion.strip()
            if completion.startswith("```"):
                completion = completion.split("```", 2)[1]
            parsed = json.loads(completion)
            if tavily_failed:
                parsed['litigation_risk'] = 'UNKNOWN'
                parsed['promoter_risk'] = 'UNKNOWN'
                parsed['risk_flag'] = 'Tavily search failed, risks unknown.'
            return parsed
        except Exception as e:
            print(f"Claude research JSON parse error: {e}")
            return {
                "negative_findings": [],
                "positive_findings": [],
                "litigation_risk": "UNKNOWN" if tavily_failed else "LOW",
                "promoter_risk": "UNKNOWN" if tavily_failed else "LOW",
                "sector_outlook": "NEUTRAL",
                "research_summary": "Research failed.",
                "risk_flag": "Tavily search failed, risks unknown." if tavily_failed else ""
            }
    except Exception as e:
        print(f"Claude research API error: {e}")
        return {
            "negative_findings": [],
            "positive_findings": [],
            "litigation_risk": "UNKNOWN" if tavily_failed else "LOW",
            "promoter_risk": "UNKNOWN" if tavily_failed else "LOW",
            "sector_outlook": "NEUTRAL",
            "research_summary": "Research failed.",
            "risk_flag": "Tavily search failed, risks unknown." if tavily_failed else ""
        }
