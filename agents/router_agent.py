import os
import re
import json
import urllib.request
from typing import Dict, Any

class RouterAgent:
    name = "Central Router Agent"

    def __init__(self):
        self.routing_rules = {
            'career': [
                'career', 'framework', 'progression', 'promotion', 'competenc', 'competency', 'expectations', 'skill', 
                'ux track', 'quality control', 'qc testing', 'app dev', 'professional services', 'csm', 'ba'
            ],
            'insurance': [
                'insurance', 'medical cover', 'health insurance', 'hospital', 'apollo', 'fortis', 'max healthcare', 
                'aster cmi', 'cashless', 'reimbursement', 'claims', 'benefits manual', 'dependent', 'maternity'
            ],
            'incentive': [
                'sti', 'vp', 'variable pay', 'incentive', 'bonus', 'payout', 'operating profit', 'ebitda', 
                'sales growth', 'org parameter'
            ],
            'holiday': [
                'holiday', 'holidays', 'calendar', 'public holiday', 'restricted holiday', 'optional holiday', 
                'diwali', 'republic day', 'gandhi jayanti', 'independence day'
            ],
            'recruitment': [
                'recruit', 'hiring', 'selection', 'interview', 'evaluat', 'referral', 'refer', 'candidate'
            ],
            'compliance': [
                'conduct', 'ethics', 'whistleblower', 'pep', 'device directive', 'handheld', 'personal device', 
                'usb', 'it user', 'core values', 'anti-corruption', 'bribery'
            ],
            'posh': [
                'posh', 'harassment', 'sexual harassment', 'icc', 'complaint', 'ananya sharma', 'confidential report'
            ],
            'local_guidelines': [
                'mobile', 'reimbursement', 'local', 'india hr', 'guidelines', 'core hours', 'attendance', 
                'probation', 'wfh', 'home setup', 'allowance'
            ],
            'travel': [
                'travel', 'booking', 'flight', 'hotel', 'per diem', 'cwt', 'creche', 'day-care', 'resignation', 
                'exit formalities', 'clearance', 'notice period', 'lwd', 'settlement'
            ]
        }

        self.out_of_scope_keywords = [
            'cricket', 'bitcoin', 'crypto', 'price of', 'weather', 'recipe', 'cook', 'react.js', 'javascript', 
            'python programming', 'how to code', 'teach me', 'football', 'movie', 'song', 'joke', 'capital of'
        ]

    def _clean(self, text: str) -> str:
        return text.lower().strip()

    def _correct_typos(self, text: str) -> str:
        typos = {
            r'\bhoilday\b': 'holiday',
            r'\bholday\b': 'holiday',
            r'\bholliday\b': 'holiday',
            r'\bhoildays\b': 'holidays',
            r'\bholdays\b': 'holidays',
            r'\binsurence\b': 'insurance',
            r'\binsurace\b': 'insurance',
            r'\binsruance\b': 'insurance',
            r'\bcompetancy\b': 'competency',
            r'\bcompetancies\b': 'competencies',
            r'\bprogession\b': 'progression',
            r'\breimbersment\b': 'reimbursement',
            r'\breimburssment\b': 'reimbursement',
            r'\bwistleblower\b': 'whistleblower',
            r'\bwhistle-blower\b': 'whistleblower',
            r'\bcarer\b': 'career',
            r'\bcarere\b': 'career'
        }
        corrected = text
        for typo, correction in typos.items():
            corrected = re.sub(typo, correction, corrected)
        return corrected

    def route_llm(self, query: str) -> Dict[str, Any]:
        """Routes query using dynamic LLM calls via urllib."""
        gemini_key = os.environ.get("GEMINI_API_KEY")
        openai_key = os.environ.get("OPENAI_API_KEY")
        
        prompt = (
            f"You are the central Router Agent for ABC Company's Enterprise HR Portal. Your primary tasks are:\n"
            f"1. Scope Verification: Determine if the query is an HR-related query. If not, mark 'is_hr' as false.\n"
            f"2. Completeness Check: If the employee is asking about insurance details but has not provided details like the insurance type, hospital name, or claim type, mark 'missing_input' as true.\n"
            f"3. Specialist Routing: Map valid queries to one of these categories: 'career', 'insurance', 'incentive', 'holiday', 'recruitment', 'compliance', 'posh', 'local_guidelines', 'travel'.\n\n"
            f"Format your response as a strict JSON with keys: 'is_hr' (bool), 'missing_input' (bool), 'category' (string or null), 'confidence' (float 0.0-1.0).\n\n"
            f"Query: {query}\n\n"
            f"JSON Output:"
        )

        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_key}"
                payload = json.dumps({
                    "contents": [{"parts": [{"text": prompt}]}]
                }).encode("utf-8")
                
                req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=10) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    txt = res_data["candidates"][0]["content"]["parts"][0]["text"]
                    match = re.search(r'\{.*\}', txt, re.DOTALL)
                    if match:
                        return json.loads(match.group(0))
            except Exception as e:
                print(f"Router LLM (Gemini) failed: {e}")

        if openai_key:
            try:
                url = "https://api.openai.com/v1/chat/completions"
                payload = json.dumps({
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.0
                }).encode("utf-8")
                
                req = urllib.request.Request(
                    url,
                    data=payload,
                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {openai_key}"}
                )
                with urllib.request.urlopen(req, timeout=10) as response:
                    res_data = json.loads(response.read().decode("utf-8"))
                    txt = res_data["choices"][0]["message"]["content"]
                    match = re.search(r'\{.*\}', txt, re.DOTALL)
                    if match:
                        return json.loads(match.group(0))
            except Exception as e:
                print(f"Router LLM (OpenAI) failed: {e}")

        return {}

    def analyze_query(self, query: str) -> Dict[str, Any]:
        """Performs scope analysis, missing input detection, and category routing."""
        cleaned_query = self._clean(query)
        
        # Apply typo correction before routing and validation checks
        cleaned_query = self._correct_typos(cleaned_query)

        # 1. Try LLM Routing first if available
        llm_result = self.route_llm(query)
        if llm_result:
            return {
                "is_hr": llm_result.get("is_hr", True),
                "missing_input": llm_result.get("missing_input", False),
                "category": llm_result.get("category", "general"),
                "confidence": llm_result.get("confidence", 0.95),
                "method": "LLM Router"
            }

        # 2. Simulator Routing (Rule-based fallbacks)
        is_hr = True
        for oos in self.out_of_scope_keywords:
            if oos in cleaned_query:
                is_hr = False
                break
        
        hr_indicators = ['policy', 'hr', 'leave', 'holiday', 'hoilday', 'holday', 'insurance', 'insurence', 'insruance', 'pay', 'compensat', 'salary', 'work', 'job', 'competenc', 'office', 'reimburse', 'benefit', 'whistleblower', 'wistleblower', 'ethics', 'travel', 'exit', 'notice', 'probation', 'career', 'progress', 'hiring', 'referral', 'posh', 'harassment', 'icc', 'creche', 'daycare']
        if not is_hr or (not any(ind in cleaned_query for ind in hr_indicators) and len(cleaned_query.split()) < 4):
            if not any(greet in cleaned_query for greet in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
                is_hr = False

        missing_input = False
        if 'insurance' in cleaned_query:
            words = cleaned_query.split()
            if len(words) <= 4 and not any(k in cleaned_query for k in ['apollo', 'fortis', 'max', 'aster', 'claim', 'hospital', 'coverage', 'limit', 'maternity']):
                missing_input = True

        assigned_category = "general"
        highest_score = 0
        
        for category, keywords in self.routing_rules.items():
            score = 0
            for kw in keywords:
                matches = len(re.findall(r'\b' + re.escape(kw) + r'\w*', cleaned_query))
                if matches > 0:
                    score += matches * 2
                elif kw in cleaned_query:
                    score += 1
            
            if score > highest_score:
                highest_score = score
                assigned_category = category

        if not is_hr:
            return {
                "is_hr": False,
                "missing_input": False,
                "category": None,
                "confidence": 0.99,
                "method": "Rule-based Router"
            }

        return {
            "is_hr": True,
            "missing_input": missing_input,
            "category": assigned_category,
            "confidence": 0.85 if highest_score > 0 else 0.50,
            "method": "Rule-based Router"
        }
