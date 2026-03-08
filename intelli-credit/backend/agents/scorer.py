import os
from utils import report_generator
from utils import pdf_reader
from datetime import datetime
import requests
from dotenv import load_dotenv

load_dotenv()
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
CLAUDE_SYSTEM_CONTEXT = pdf_reader.CLAUDE_SYSTEM_CONTEXT

def calculate_score(master_data, research_data, officer_notes):
    deductions = []
    additions = []
    fraud_signals = master_data.get('fraud_signals', [])
    financial_data = master_data.get('financial_data', {})
    # CHARACTER
    char_score = 25
    if research_data.get('litigation_risk') == 'HIGH':
        char_score -= 8
        deductions.append('Litigation risk HIGH (-8)')
    if research_data.get('promoter_risk') == 'HIGH':
        char_score -= 5
        deductions.append('Promoter risk HIGH (-5)')
    if any('CRITICAL' in s for s in fraud_signals):
        char_score -= 5
        deductions.append('Critical fraud signals (-5)')
    if len(research_data.get('negative_findings', [])) > 2:
        char_score -= 3
        deductions.append('>2 negative findings (-3)')
    if not research_data.get('negative_findings'):
        char_score += 3
        additions.append('No negative findings (+3)')
    # Officer notes red flag logic
    officer_red_flags = ["evasive", "could not produce", "capacity", "salary delay"]
    for flag in officer_red_flags:
        if flag in officer_notes.lower():
            char_score -= 2
            deductions.append(f'Officer notes: {flag} (-2)')
    char_score = min(max(char_score, 0), 25)
    # CAPACITY
    cap_score = 12
    net_profit = financial_data.get('net_profit', None)
    total_emi = financial_data.get('total_emi', None)
    dscr = None
    if net_profit is not None and total_emi is not None:
        try:
            dscr = net_profit / total_emi if total_emi else 0
        except Exception:
            dscr = 0
    if dscr is not None:
        if dscr > 2.0:
            cap_score = 25
            additions.append('DSCR > 2.0 (+25)')
        elif dscr >= 1.5:
            cap_score = 20
            additions.append('DSCR 1.5-2.0 (+20)')
        elif dscr >= 1.0:
            cap_score = 15
            additions.append('DSCR 1.0-1.5 (+15)')
        elif dscr < 1.0:
            cap_score = 8
            deductions.append('DSCR < 1.0 (-8)')
    cap_score = min(max(cap_score, 0), 25)
    # CAPITAL
    capital_score = 10
    debt_equity = financial_data.get('debt_equity', None)
    if debt_equity is not None:
        if debt_equity < 1.0:
            capital_score = 20
            additions.append('D/E < 1.0 (+20)')
        elif debt_equity < 2.0:
            capital_score = 15
            additions.append('D/E 1.0-2.0 (+15)')
        elif debt_equity < 3.0:
            capital_score = 10
            additions.append('D/E 2.0-3.0 (+10)')
        elif debt_equity >= 3.0:
            capital_score = 5
            deductions.append('D/E > 3.0 (-5)')
    capital_score = min(max(capital_score, 0), 20)
    # COLLATERAL
    coll_score = 15
    if any('already mortgaged' in s.lower() for s in fraud_signals) or 'already mortgaged' in officer_notes.lower():
        coll_score -= 8
        deductions.append('Collateral already mortgaged (-8)')
    if 'free and clear' in officer_notes.lower():
        coll_score += 5
        additions.append('Collateral free and clear (+5)')
    if any(x in officer_notes.lower() for x in ['overvalued', 'disputed']):
        coll_score -= 5
        deductions.append('Collateral overvalued/disputed (-5)')
    coll_score = min(max(coll_score, 0), 20)
    # CONDITIONS
    cond_score = 6
    sector_outlook = research_data.get('sector_outlook', 'NEUTRAL')
    if sector_outlook == 'POSITIVE':
        cond_score = 10
        additions.append('Sector outlook positive (+10)')
    elif sector_outlook == 'NEUTRAL':
        cond_score = 6
    elif sector_outlook == 'NEGATIVE':
        cond_score = 3
        deductions.append('Sector outlook negative (-3)')
    cond_score = min(max(cond_score, 0), 10)
    # TOTAL
    total_score = char_score + cap_score + capital_score + coll_score + cond_score
    if total_score >= 75:
        decision = 'APPROVE'
    elif total_score >= 60:
        decision = 'CONDITIONAL APPROVE'
    else:
        decision = 'REJECT'
    requested_amount = financial_data.get('loan_amount', 0)
    if decision == 'APPROVE':
        recommended_amount = requested_amount
    elif decision == 'CONDITIONAL APPROVE':
        recommended_amount = requested_amount * 0.6
    else:
        recommended_amount = 0
    # Risk premium
    base_rate = 9.5
    premium = 0
    premium += 0.5 * sum(1 for s in fraud_signals if 'CRITICAL' in s)
    if research_data.get('litigation_risk') == 'HIGH':
        premium += 1.0
    if sector_outlook == 'NEGATIVE':
        premium += 0.5
    interest_rate = base_rate + premium
    # Explanation
    explanation = (
        f"Decision: {decision}. Score: {total_score}/100.\n"
        f"Key reasons: {', '.join(deductions + additions)}\n"
        f"Character ({char_score}/25): {', '.join([d for d in deductions if 'Character' in d] + [a for a in additions if 'Character' in a])}\n"
        f"Capacity ({cap_score}/25): DSCR = {dscr if dscr is not None else 'unknown'}\n"
        f"Capital ({capital_score}/20): D/E = {debt_equity if debt_equity is not None else 'unknown'}\n"
        f"Collateral ({coll_score}/20): {officer_notes}\n"
        f"Conditions ({cond_score}/10): Sector outlook = {sector_outlook}\n"
    )
    scoring_result = {
        'character': char_score,
        'capacity': cap_score,
        'capital': capital_score,
        'collateral': coll_score,
        'conditions': cond_score,
        'total_score': total_score,
        'decision': decision,
        'recommended_amount': recommended_amount,
        'interest_rate': interest_rate,
        'explanation': explanation,
        'five_cs': {
            'character': char_score,
            'capacity': cap_score,
            'capital': capital_score,
            'collateral': coll_score,
            'conditions': cond_score
        }
    }
    return scoring_result

def generate_cam_report(master_data, research_data, scoring_result, officer_notes):
    try:
        company_name = master_data.get('company_name', 'Unknown')
        financial_data = master_data.get('financial_data', {})
        fraud_signals = master_data.get('fraud_signals', [])
        research_summary = research_data.get('research_summary', '')
        total_score = scoring_result.get('total_score', 0)
        decision = scoring_result.get('decision', '')
        prompt = (
            f"{CLAUDE_SYSTEM_CONTEXT}\n"
            f"You are a senior Indian bank credit officer. Write a formal Credit Appraisal Memo (CAM) for:\n"
            f"Company: {company_name}\n"
            f"Loan Request: ₹15 Crore Working Capital\n"
            f"Use this data:\n"
            f"Financial Summary: {financial_data}\n"
            f"Fraud Signals: {fraud_signals}\n"
            f"Research Findings: {research_summary}\n"
            f"Officer Notes: {officer_notes}\n"
            f"Score: {total_score}/100\n"
            f"Decision: {decision}\n"
            "Write the CAM with these sections:\n"
            "1. Executive Summary (decision + 3 key reasons)\n"
            "2. Company Background\n"
            "3. Financial Analysis (Five Cs)\n"
            "4. Risk Factors (numbered list with evidence)\n"
            "5. Positive Factors\n"
            "6. Recommendation (loan amount + interest rate + conditions)\n"
            "Use formal Indian banking language. Reference Indian regulations where relevant. Be specific — cite actual numbers from the data provided."
        )
        headers = {
            "x-api-key": ANTHROPIC_API_KEY,
            "Content-Type": "application/json"
        }
        data = {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 4096,
            "system": CLAUDE_SYSTEM_CONTEXT,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        response = requests.post(
            "https://api.anthropic.com/v1/messages", json=data, headers=headers, timeout=90
        )
        response.raise_for_status()
        result = response.json()
        cam_text = result.get("content", "")
        # Remove code block markers if present
        cam_text = cam_text.strip()
        if cam_text.startswith("```"):
            cam_text = cam_text.split("```", 2)[1]
        filepath = report_generator.create_word_cam(cam_text, scoring_result, company_name)
        return filepath
    except Exception as e:
        print(f"CAM report generation failed: {e}")
        return None
