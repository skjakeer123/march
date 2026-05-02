"""
General question answering service for insurance concepts and system help.
"""
import os
import logging
from typing import Dict, Any, List

import google.generativeai as genai   
from dotenv import load_dotenv

from prompts import GENERAL_QA_PROMPT
from cache import cache
from semantic_matcher import get_semantic_matcher

# Import prompt_manager for custom prompt support
# Uses custom prompt if available, falls back to default otherwise
try:
    from prompt_manager import get_prompt as _get_custom_prompt, log_prompt_sent
    def get_effective_prompt(prompt_name: str, default: str) -> str:
        """Get custom prompt if available, fallback to default."""
        custom = _get_custom_prompt(prompt_name)
        return custom if custom else default
except ImportError:
    def get_effective_prompt(prompt_name: str, default: str) -> str:
        """Fallback: always use default when prompt_manager not available."""
        return default
    def log_prompt_sent(*args, **kwargs):
        pass

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


class GeneralQAHandler:
    """Handles general questions about insurance concepts and system usage"""
    
    def __init__(self):
        self.api_key = os.getenv('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY must be set in the environment")
        
        # Initialize the Google GenAI client
        self.client = genai.Client(api_key=self.api_key)
        
        # Use Pro model for quality answers
        self.model_name = "gemini-2.5-pro"
        
        # Initialize semantic matcher
        self.semantic_matcher = get_semantic_matcher()
        logger.info("Semantic matcher initialized for general Q&A")
        
        # Structured quick responses with semantic matching
        # Format: {category: {"reference_questions": [...], "response": "..."}}
        self.quick_responses_semantic = {
            "greeting": {
                "reference_questions": [
                    "Hi", "Hello", "Hey", "Good morning", "Good afternoon", 
                    "Good evening", "Greetings", "Hi there", "Hello there"
                ],
                "response": "Hi! 👋 I'm your 24x7 AI insurance guide, here to help you understand any **policy's terms, features, and hidden clauses — transparently and without bias** so you can chose the best insurance policy that suits you.",
                "follow_up": "Select any [ACTION:BROWSE_POLICIES]policy[/ACTION] and we can unfold the best **benefits and common pitfalls to avoid** in that policy",
                "threshold": 0.80
            },
            "policy_recommendation": {
                "reference_questions": [
                    "Suggest a policy", "Best policy", "Recommend a policy",
                    "Which policy is best", "What policy should I buy",
                    "Best insurance for me", "Suggest me insurance",
                    "Which insurance to buy", "Best policy for me"
                ],
                "response": "Unfortunately, I cannot suggest policies directly. However, I can help you make an informed decision. **[ACTION:BROWSE_POLICIES]Browse and select policies[/ACTION]** from the sidebar, and I'll analyze their features like claim ratio, copayment and network hospitals along with **key limitations and loopholes**",
                "follow_up": None,
                "threshold": 0.80
            },
            "copayment": {
                "reference_questions": [
                    "What is copayment", "What is co-payment", "Explain copayment",
                    "Tell me about copayment", "What does copayment mean",
                    "Co payment meaning", "Define copayment"
                ],
                "response": "**Co-payment** is the percentage of medical expenses you pay from your own pocket, even after insurance kicks in. It's **cost-sharing** between you and the insurer. For example, with 20% co-payment on a ₹1 lakh bill, you pay ₹20,000 and insurance covers ₹80,000. **Lower co-payment means better coverage** but usually higher premiums.",
                "follow_up": "Explore our [ACTION:POLICY_FEATURES]policy features[/ACTION] section to understand the must have policy features in a health insurance policy",
                "threshold": 0.80
            },
            "sum_insured": {
                "reference_questions": [
                    "What is sum insured", "Explain sum insured", "Sum insured meaning",
                    "What does sum insured mean", "Coverage amount", "Insurance coverage limit"
                ],
                "response": "**Sum Insured** is the maximum amount your insurance company will pay for medical expenses in a policy year. It's your **coverage limit**. For example, with ₹5 lakh sum insured, insurance covers up to ₹5 lakh of bills; anything above comes from your pocket. **Families typically need ₹5-10 lakh minimum** based on healthcare costs.",
                "follow_up": "Explore our [ACTION:POLICY_FEATURES]policy features[/ACTION] section to understand the must have policy features in a health insurance policy",
                "threshold": 0.80
            },
            "claim_settlement_ratio": {
                "reference_questions": [
                    "What is claim settlement ratio", "What is CSR", "Explain claim settlement ratio",
                    "Claim settlement ratio meaning", "What does CSR mean",
                    "Tell me about claim settlement ratio"
                ],
                "response": "**Claim Settlement Ratio (CSR)** is the percentage of claims approved by an insurance company. It shows **how reliable an insurer is** in settling claims. For example, 95% CSR means 95 out of 100 claims approved. **Always look for CSR above 90%** before buying for better reliability and peace of mind during emergencies.",
                "follow_up": "Explore our [ACTION:POLICY_FEATURES]policy features[/ACTION] section to understand the must have policy features in a health insurance policy",
                "threshold": 0.80
            },
            "waiting_period": {
                "reference_questions": [
                    "What is waiting period", "Explain waiting period", "Waiting period meaning",
                    "What does waiting period mean", "Tell me about waiting period",
                    "When does coverage start"
                ],
                "response": "**Waiting Period** is the time you must wait after buying a policy before certain benefits become active. **Three types**: Initial (30 days), Specific diseases (2-4 years), and Pre-existing conditions (2-4 years). It's a **cooling off period** before full coverage starts, so shorter waiting periods are better.",
                "follow_up": "Explore our [ACTION:POLICY_FEATURES]policy features[/ACTION] section to understand the must have policy features in a health insurance policy",
                "threshold": 0.80
            },
            "how_to_compare": {
                "reference_questions": [
                    "How to compare policies", "How do I compare policies",
                    "Compare insurance policies", "How to compare insurance",
                    "Policy comparison", "Compare different policies"
                ],
                "response": "To **compare policies**, select 2-3 policies from the sidebar and click the **'Compare' button**. You can compare claim settlement ratio, network hospitals, coverage benefits, waiting periods, and premiums. **Focus on what matters most** to you - coverage quality, cost, or flexibility.",
                "follow_up": None,
                "threshold": 0.80
            },
            "insurance_types": {
                "reference_questions": [
                    "What types of insurance", "Types of insurance", "Insurance types",
                    "Different types of insurance", "Kinds of insurance",
                    "What insurance types are there"
                ],
                "response": "**Essential insurance types**: **Health Insurance** (medical expenses and hospitalization - most important), **Life Insurance** (family financial security), and **Motor Insurance** (vehicle coverage - mandatory). For most people, **health insurance is the top priority** for financial protection against healthcare costs.",
                "follow_up": None,
                "threshold": 0.80
            },
            "importance": {
                "reference_questions": [
                    "Importance of insurance", "Why need insurance", "Why is insurance important",
                    "Benefits of insurance", "Why buy insurance", "Why should I have insurance"
                ],
                "response": "**Insurance is crucial** for financial planning because it **protects you from unexpected medical expenses**, provides **peace of mind** during emergencies, offers **tax benefits** (save up to ₹25,000 under Section 80D), and ensures **family security** for quality healthcare without financial stress.",
                "follow_up": None,
                "threshold": 0.80
            },
            "how_to_choose": {
                "reference_questions": [
                    "How do I choose right insurance", "How to choose right policy",
                    "How do I choose the right health insurance plan", "How to choose the right health insurance",
                    "How to choose the best health insurance", "How do I select the right insurance",
                    "What factors to consider when choosing", "Criteria for selecting insurance",
                    "What to look for in insurance", "How to evaluate insurance policies",
                    "What should I consider before choosing", "How do I choose a right policy",
                    "What to look in insurance policies", "What should I look for in a policy",
                    "What to check in insurance", "What features to look for",
                    "How to select right insurance", "What matters when choosing insurance",
                    "Key things to look for in insurance", "What to consider when selecting insurance",
                    "What are things to consider before buying a policy", "Things to look for in policy"
                ],
                "response": "**Key factors when choosing insurance**: Look for **90%+ Claim Settlement Ratio** (reliability), **large network hospitals** (cashless treatment), **adequate coverage** (₹5-10 lakhs for families), **shorter waiting periods**, and **reasonable premiums**. Use our filters to narrow down policies or Explore the [ACTION:POLICY_FEATURES]Policy Features[/ACTION] section to understand more about must have features and common pitfalls in buying health insurance",
                "follow_up": "Explore our [ACTION:POLICY_FEATURES]policy features[/ACTION] section to understand the must have policy features in a health insurance policy",
                "threshold": 0.75
            },
            "common_pitfalls": {
                "reference_questions": [
                    "Common pitfalls in buying health insurance", "Common mistakes in buying insurance",
                    "What to avoid when buying insurance", "Common errors in insurance purchase",
                    "Mistakes to avoid in health insurance", "What not to do when buying insurance",
                    "Pitfalls in buying health insurance policy"
                ],
                "response": "**Common mistakes to avoid**: Not reading **policy exclusions** (know what's NOT covered), choosing **insufficient coverage** (₹3 lakhs often inadequate), hiding **pre-existing conditions** (claims get rejected), focusing only on **low premiums** (compromises coverage), and ignoring **waiting periods**. Always compare policies, read fine print, and **declare all health conditions honestly** for smooth claims.",
                "follow_up": "Select any policy and we can unfold the best benefits and common pitfalls to avoid in that policy",
                "threshold": 0.80
            },
            "salary_planning": {
                "reference_questions": [
                    "How to factor in salary before buying insurance", "Factor salary before buying health insurance",
                    "Salary consideration for insurance", "How much coverage based on salary",
                    "Insurance coverage based on income", "Salary and insurance planning",
                    "How to calculate insurance based on salary"
                ],
                "response": "**General rule**: Your health insurance sum insured should be **at least 50% of your annual salary** or ₹5-10 lakhs, whichever is higher. For example, ₹10 lakh salary → minimum ₹5-10 lakh coverage. Consider **medical inflation** (10-15%/year), **family size**, and **city healthcare costs**. Higher income earners should opt for ₹15-25 lakh coverage for comprehensive protection.",
                "follow_up": "Chose a right fit between a top up plan and a base plan to maximise your coverage with less premium",
                "threshold": 0.80
            },
            "company_vs_individual": {
                "reference_questions": [
                    "Company provided group medical insurance separate policy", "Should I buy separate policy if I have company insurance",
                    "Group insurance vs individual policy", "Company insurance vs personal insurance",
                    "Do I need individual policy with company insurance", "Corporate insurance vs personal policy"
                ],
                "response": "**Yes, buy a separate individual policy!** Company insurance has **key limitations**: Coverage ends when you leave the job, **lower sum insured** (₹2-5 lakhs often insufficient), no **portability**, and limited **customization**. Individual policy gives **lifelong coverage**, higher sum insured, **tax benefits** (Section 80D), and **portability** between insurers. Use company policy as backup, not primary coverage.",
                "follow_up": None,
                "threshold": 0.80
            },
            "base_vs_topup": {
                "reference_questions": [
                    "Difference between base policy and top up", "Base policy vs top up",
                    "What is base policy and top up", "Base vs top up insurance",
                    "Difference between base and top up insurance", "Explain base and top up policy"
                ],
                "response": "**Base policy** provides coverage from ₹0 (first rupee), while **top-up** (super top-up) activates only after a threshold (deductible). Example: Base ₹5 lakh + Top-up ₹10 lakh with ₹5 lakh deductible → first ₹5L from base, next ₹10L from top-up. **Top-ups are cheaper** (50-70% less premium) but require base policy first. Best strategy: **₹5-10 lakh base + ₹15-20 lakh top-up** for cost-effective high coverage.",
                "follow_up": None,
                "threshold": 0.80
            },
            "premium_factors": {
                "reference_questions": [
                    "What factors influence insurance premiums", "What affects premium",
                    "Factors affecting insurance cost", "What determines premium amount",
                    "Why is my premium high", "What influences insurance price",
                    "Factors that affect premium"
                ],
                "response": "**Factors affecting premiums**: **Age** (increases with age), **medical history** (pre-existing conditions cost more), **sum insured** (higher coverage = higher premium), **lifestyle** (smoking/drinking), **family size** (more members = higher cost), **location** (urban vs rural), and **policy features** (lower waiting periods, zero co-payment = higher premium). **Maintain good health and compare multiple policies** for best rates.",
                "follow_up": None,
                "threshold": 0.80
            },
            # ============================================================================
            # POLICY FEATURES Q&A - Must Have Features
            # ============================================================================
            "hospital_network": {
                "reference_questions": [
                    "What is hospital network", "Explain hospital network", "Hospital network meaning",
                    "What does hospital network mean", "Tell me about network hospitals",
                    "Cashless hospitals", "What are network hospitals"
                ],
                "response": "**Hospital Network** refers to hospitals empaneled with your insurance company for **cashless treatment**. At network hospitals, the insurer settles bills directly; you don't pay upfront. At non-network hospitals, you pay first and claim reimbursement later. **Larger network means more convenience**. Look for **5,000+ network hospitals** for good coverage.",
                "follow_up": "Do you prefer cashless treatment or are you okay with reimbursement?",
                "threshold": 0.80
            },
            "room_rent": {
                "reference_questions": [
                    "What is room rent", "Explain room rent", "Room rent meaning",
                    "What does room rent limit mean", "Tell me about room rent limits",
                    "Hospital room charges", "Room rent cap"
                ],
                "response": "**Room Rent** limits define the maximum daily amount insurer pays for your hospital room. If you exceed this limit, **proportionate deduction** applies to your entire claim. Example: If limit is ₹2,000/day but you use ₹3,000 room (50% higher), entire claim reduces by 33%. **Always choose policies with no room rent limit** or very high limits (2% of SI or above).",
                "follow_up": "Would you like to see policies with no room rent restrictions?",
                "threshold": 0.80
            },
            "restoration_benefit": {
                "reference_questions": [
                    "What is restoration benefit", "Explain restoration benefit", "Restoration meaning",
                    "What does restoration benefit mean", "Tell me about sum insured restoration",
                    "Refill of sum insured", "Restoration of coverage"
                ],
                "response": "**Restoration Benefit** automatically **restores your sum insured** if it gets exhausted during the policy year. Example: With ₹5 lakh SI and 100% restoration, if first claim uses ₹4 lakh, you still have ₹5 lakh available for future claims. Look for **100% restoration** (some policies offer unlimited restoration). It's a **must-have safety net** for multiple hospitalizations.",
                "follow_up": "How many times have you needed hospitalization in a year?",
                "threshold": 0.80
            },
            "pre_post_hospitalization": {
                "reference_questions": [
                    "What is pre post hospitalization", "Explain pre hospitalization", "Post hospitalization meaning",
                    "Pre and post hospitalization coverage", "Tell me about pre post hospitalization",
                    "Medical expenses before hospitalization", "Expenses after discharge"
                ],
                "response": "**Pre-Hospitalization Coverage** pays for medical expenses (tests, consultations, medicines) before admission. **Post-Hospitalization Coverage** pays for expenses after discharge (follow-ups, medicines, rehab). Standard coverage is **30-60 days Pre + 60-90 days Post**. Better policies offer **60-90 days Pre + 180-365 days Post**. Essential for recovery costs and diagnostics.",
                "follow_up": "Have you considered the costs of post-discharge care in your budget?",
                "threshold": 0.80
            },
            # ============================================================================
            # POLICY FEATURES Q&A - Good to Have Features
            # ============================================================================
            "no_claim_bonus": {
                "reference_questions": [
                    "What is no claim bonus", "Explain no claim bonus", "No claim bonus meaning",
                    "What does NCB mean", "Tell me about no claim bonus",
                    "Bonus for not claiming", "NCB in health insurance"
                ],
                "response": "**No Claim Bonus (NCB)** rewards you for not filing claims by **increasing your sum insured** every claim-free year. Typical: **10-50% increase per year** up to 100-200% of base SI. Example: ₹5 lakh policy with 50% NCB becomes ₹7.5 lakh after 1 year, ₹10 lakh after 2 years (no claims). **Supercharge your coverage without extra premium**.",
                "follow_up": "How important is premium affordability versus coverage for you?",
                "threshold": 0.80
            },
            "disease_sub_limits": {
                "reference_questions": [
                    "What are disease sub limits", "Explain disease sub limits", "Disease sub limits meaning",
                    "What does sub limit mean", "Tell me about disease sub limits",
                    "Capping on diseases", "Disease wise limits"
                ],
                "response": "**Disease Sub-Limits** cap the maximum amount insurer pays for specific diseases (e.g., cataract: ₹40,000, knee replacement: ₹2 lakh), even if your SI is higher. These limits force **high out-of-pocket expenses** for expensive treatments. **Always prefer policies with zero disease sub-limits** or at least high limits (50-100% of SI).",
                "follow_up": "Do you have any specific health conditions that might need expensive treatment?",
                "threshold": 0.80
            },
            "alternate_treatment": {
                "reference_questions": [
                    "What is alternate treatment coverage", "Explain alternate treatment", "AYUSH coverage meaning",
                    "What does alternate treatment mean", "Tell me about AYUSH coverage",
                    "Ayurveda coverage", "Homeopathy insurance"
                ],
                "response": "**Alternate Treatment Coverage** includes **AYUSH** (Ayurveda, Yoga, Unani, Siddha, Homeopathy) treatments in addition to allopathy. Many policies now cover AYUSH treatments up to full SI at empaneled centers. Growing trend as alternative medicine gains acceptance. Look for policies with **AYUSH coverage at par with allopathy** (no separate sub-limits).",
                "follow_up": "Do you prefer alternative medicine treatments like Ayurveda or Homeopathy?",
                "threshold": 0.80
            },
            "maternity_care": {
                "reference_questions": [
                    "What is maternity coverage", "Explain maternity care", "Maternity benefits meaning",
                    "What does maternity coverage mean", "Tell me about maternity benefits",
                    "Pregnancy coverage", "Delivery expenses coverage"
                ],
                "response": "**Maternity Coverage** pays for **pregnancy, delivery, and newborn baby expenses**. Includes normal/C-section delivery, pre-natal, post-natal care, and complications. Standard waiting period: **9 months to 4 years**. Coverage: **₹50,000 to full SI**. Essential for couples planning a family. Check for **lower waiting periods** (9-24 months) and **higher maternity limits**.",
                "follow_up": "Are you planning to start or expand your family soon?",
                "threshold": 0.80
            },
            "newborn_care": {
                "reference_questions": [
                    "What is newborn coverage", "Explain newborn care", "Newborn baby coverage meaning",
                    "What does newborn care mean", "Tell me about baby coverage",
                    "New baby insurance", "Infant coverage"
                ],
                "response": "**Newborn Care** covers your baby from birth, including **vaccinations, congenital conditions, and neonatal ICU**. Best policies cover baby **from Day 1** with no waiting period. Standard coverage: **₹50,000 to full SI**. Baby gets automatically covered for **90 days**, then must be added as member. Essential if planning maternity, as NICU costs can exceed ₹5 lakhs.",
                "follow_up": "Are you looking for comprehensive maternity and newborn coverage?",
                "threshold": 0.80
            },
            "health_checkups": {
                "reference_questions": [
                    "What are health checkups", "Explain health checkup benefit", "Preventive health checkup meaning",
                    "What does health checkup coverage mean", "Tell me about annual health checkup",
                    "Free health checkup", "Preventive checkup benefit"
                ],
                "response": "**Health Checkup** benefit provides **annual preventive health screening** (blood tests, X-ray, ECG, etc.) at no extra cost. Standard coverage: **₹500-5,000 per year**. Frequency: **Annual or every 2 years**. Helps detect diseases early, reduces claim rejections, and qualifies you for **NCB**. Choose policies with **higher health checkup limits** (₹3,000+) and annual frequency.",
                "follow_up": "When was your last comprehensive health checkup?",
                "threshold": 0.80
            },
            # ============================================================================
            # POLICY FEATURES Q&A - Add-on Features
            # ============================================================================
            "domiciliary": {
                "reference_questions": [
                    "What is domiciliary treatment", "Explain domiciliary care", "Home treatment meaning",
                    "What does domiciliary mean", "Tell me about domiciliary hospitalization",
                    "Treatment at home", "Home hospitalization"
                ],
                "response": "**Domiciliary Treatment** covers medical treatment taken **at home instead of hospital** when hospitalization is not feasible (illness severity, lack of beds, doctor's advice). Minimum requirement: **Treatment duration > 3 days**. Coverage: Up to SI. Saves hospital costs and provides **home comfort**. Rare but valuable during pandemics or for bedridden patients.",
                "follow_up": "Do you or your family have any chronic conditions requiring frequent home care?",
                "threshold": 0.80
            },
            "outpatient_department": {
                "reference_questions": [
                    "What is OPD coverage", "Explain OPD", "Outpatient department meaning",
                    "What does OPD mean", "Tell me about OPD benefits",
                    "Doctor consultation coverage", "OPD expenses"
                ],
                "response": "**OPD (Outpatient Department) Coverage** pays for **doctor consultations, diagnostics, and medicines** without hospitalization. Standard coverage: **₹3,000-10,000 per year**. Includes GP visits, specialist consultations, pharmacy bills, and tests. Premium feature that covers **80% of actual medical expenses** (most are OPD). Look for higher OPD limits and no per-visit caps.",
                "follow_up": "How often do you visit doctors for consultations and medicines annually?",
                "threshold": 0.80
            },
            "lifelong_renewal": {
                "reference_questions": [
                    "What is lifelong renewal", "Explain lifelong renewability", "Lifetime renewal meaning",
                    "What does lifelong renewal mean", "Tell me about lifetime coverage",
                    "Policy renewal after 65", "Coverage in old age"
                ],
                "response": "**Lifelong Renewal** guarantees you can **renew your policy forever**, even after 65-80 years when health issues arise. Some policies have **renewal age caps** (60-65 years), forcing you to find new insurance at higher premiums. **Always choose lifelong renewability** as healthcare needs increase with age. Essential for long-term financial security.",
                "follow_up": "Are you looking for insurance that covers you into retirement and old age?",
                "threshold": 0.80
            },
            "critical_illness": {
                "reference_questions": [
                    "What is critical illness rider", "Explain critical illness coverage", "CI rider meaning",
                    "What does critical illness rider mean", "Tell me about critical illness benefit",
                    "Cancer coverage", "Heart attack insurance"
                ],
                "response": "**Critical Illness Rider** provides **lump sum payout** (₹5-50 lakhs) on diagnosis of specified critical illnesses like cancer, heart attack, stroke, kidney failure, paralysis. Amount paid **in addition to base SI**. Helps cover treatment costs, income loss, lifestyle changes. Typical: **15-25 critical illnesses covered**. Optional add-on with extra premium (15-20% more).",
                "follow_up": "Do you have a family history of critical illnesses like cancer or heart disease?",
                "threshold": 0.80
            },
            "accident_disability": {
                "reference_questions": [
                    "What is accident disability rider", "Explain accident rider", "Personal accident coverage meaning",
                    "What does accident disability rider mean", "Tell me about accident insurance",
                    "Accidental death coverage", "Disability insurance"
                ],
                "response": "**Accident & Disability Rider** provides **financial protection** for accidental death, permanent/temporary disability. Coverage: **₹1-25 lakhs**. Pays for medical costs, income loss, rehabilitation. Includes road accidents, burns, falls, fractures. Optional add-on with minimal premium (₹200-500/year). Especially important for **active lifestyles, two-wheeler riders, and frequent travelers**.",
                "follow_up": "Do you commute daily or engage in activities with higher accident risks?",
                "threshold": 0.80
            },
        }
        
    
    async def answer_general_question(self, question: str, chat_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Answer a general question about insurance or system usage.
        
        Args:
            question: User's question
            chat_history: Previous chat messages for context (up to last 4 Q&A pairs)
        
        Returns:
            Dict with success status and formatted response
        """
        try:
            # Generate cache key
            cache_key = cache._make_key((
                "general_qa",
                question.lower().strip()
            ))
            
            # Check cache first
            cached_result = cache.get(cache_key)
            if cached_result:
                logger.info(f"General QA cache hit for: {question[:50]}...")
                return cached_result
            
            # Try semantic matching first (most robust)
            for category, data in self.quick_responses_semantic.items():
                reference_questions = data["reference_questions"]
                threshold = data.get("threshold", 0.70)
                response = data["response"]
                
                is_similar = self.semantic_matcher.is_similar_to_any(
                    question,
                    reference_questions,
                    threshold=threshold
                )
                
                if is_similar:
                    logger.info(f"Semantic match found: {category} for question: {question[:50]}...")
                    
                    # Get follow-up question from the new format or fallback to old format
                    follow_up_question = data.get("follow_up")
                    main_response = response
                    
                    # Fallback: Check if response still contains FOLLOW_UP: (for backward compatibility)
                    if not follow_up_question and "FOLLOW_UP:" in response:
                        parts = response.split("FOLLOW_UP:", 1)
                        main_response = parts[0].strip()
                        follow_up_question = parts[1].strip()
                    
                    result = {
                        "success": True,
                        "intent": "GENERAL",
                        "response": main_response,
                        "source": "semantic_quick_response",
                        "category": category
                    }
                    
                    if follow_up_question:
                        result["follow_up_question"] = follow_up_question
                    
                    cache.set(cache_key, result, ttl=3600)  # Cache for 1 hour
                    return result
            
            # Use Gemini for more complex questions (no semantic match found)
            result = await self._generate_answer(question, chat_history)
            
            # Cache for 30 minutes
            cache.set(cache_key, result, ttl=1800)
            
            return result
            
        except Exception as e:
            logger.error(f"Error answering general question: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": str(e),
                "response": "I encountered an error. Please try rephrasing your question."
            }
    
    async def _generate_answer(self, question: str, chat_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Generate answer using Gemini with chat history context"""
        
        try:
            # Format chat history (last 4 Q&A pairs)
            history_context = ""
            if chat_history:
                # Get last 8 messages (4 Q&A pairs)
                recent_history = chat_history[-8:] if len(chat_history) > 8 else chat_history
                
                history_lines = []
                for msg in recent_history:
                    role = "User" if msg.get("role") == "user" else "Assistant"
                    content = msg.get("content", "")
                    history_lines.append(f"{role}: {content}")
                
                if history_lines:
                    history_context = "\n\n**PREVIOUS CONVERSATION (for context):**\n" + "\n\n".join(history_lines)
            
            # Create prompt with chat history, use custom prompt if available
            prompt_template = get_effective_prompt("GENERAL_QA_PROMPT", GENERAL_QA_PROMPT)
            is_custom = prompt_template != GENERAL_QA_PROMPT
            logger.info(f"[PROMPT] GENERAL_QA_PROMPT - Using {'CUSTOM' if is_custom else 'DEFAULT'} prompt")
            logger.info(f"[PROMPT] Question: {question[:100]}...")
            logger.info(f"[PROMPT] Template preview: {prompt_template[:200]}...")
            prompt = prompt_template.format(
                question=question,
                chat_history=history_context
            )
            log_prompt_sent("GENERAL_QA_PROMPT", self.model_name, prompt, is_custom)

            logger.info(f"Generating general answer for: {question[:100]}...")
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=genai.types.GenerateContentConfig(
                    temperature=0.7,  # Moderate temperature for friendly, helpful responses
                    max_output_tokens=3000,  # Increased to handle Gemini 2.5 Pro thinking tokens + response
                    safety_settings=[
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE"
                        ),
                        genai.types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE"
                        ),
                    ]
                )
            )

            # Handle different response formats with robust error checking
            response_text = None

            # Try to extract text from response
            if hasattr(response, 'text') and response.text:
                response_text = response.text.strip()
            elif hasattr(response, 'candidates') and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts and len(candidate.content.parts) > 0:
                        part = candidate.content.parts[0]
                        if hasattr(part, 'text') and part.text:
                            response_text = part.text.strip()

            # Check if we got a valid response
            if not response_text:
                # Log the response structure for debugging
                logger.warning(f"Empty or blocked response from Gemini. Response: {response}")
                if hasattr(response, 'candidates') and len(response.candidates) > 0:
                    candidate = response.candidates[0]
                    if hasattr(candidate, 'finish_reason'):
                        logger.warning(f"Finish reason: {candidate.finish_reason}")
                        # If finish reason is MAX_TOKENS, it means response was cut off but partial text might exist
                        # Check if we can get partial text
                        if str(candidate.finish_reason) == "FinishReason.MAX_TOKENS":
                            if hasattr(candidate, 'content') and candidate.content:
                                if hasattr(candidate.content, 'parts') and candidate.content.parts:
                                    for part in candidate.content.parts:
                                        if hasattr(part, 'text') and part.text:
                                            response_text = part.text.strip()
                                            logger.info("Retrieved partial response from MAX_TOKENS finish")
                                            break
                    if hasattr(candidate, 'safety_ratings'):
                        logger.warning(f"Safety ratings: {candidate.safety_ratings}")

                # If still no response text after checking MAX_TOKENS
                if not response_text:
                    raise ValueError("Gemini returned an empty response. This may be due to safety filters.")

            logger.info(f"General answer generated successfully")
            
            # Extract follow-up question if present
            follow_up_question = None
            main_response = response_text
            
            if "FOLLOW_UP:" in response_text:
                parts = response_text.split("FOLLOW_UP:", 1)
                main_response = parts[0].strip()
                follow_up_question = parts[1].strip()
                logger.info(f"Extracted follow-up question: {follow_up_question[:50]}...")
            
            result = {
                "success": True,
                "intent": "GENERAL",
                "response": main_response,
                "source": "gemini"
            }
            
            if follow_up_question:
                result["follow_up_question"] = follow_up_question
            
            return result
            
        except Exception as e:
            logger.error(f"Error generating answer with Gemini Pro: {str(e)}", exc_info=True)
            # Fallback to Gemini Flash if Pro fails
            try:
                logger.info("Falling back to Gemini Flash...")
                flash_prompt_template = get_effective_prompt("GENERAL_QA_PROMPT", GENERAL_QA_PROMPT)
                is_custom_flash = flash_prompt_template != GENERAL_QA_PROMPT
                logger.info(f"[PROMPT] GENERAL_QA_PROMPT (Flash fallback) - Using {'CUSTOM' if is_custom_flash else 'DEFAULT'} prompt")
                flash_prompt = flash_prompt_template.format(
                    question=question,
                    chat_history=""  # Skip history for flash fallback
                )
                log_prompt_sent("GENERAL_QA_PROMPT", "gemini-2.0-flash", flash_prompt, is_custom_flash)
                flash_response = self.client.models.generate_content(
                    model="gemini-2.0-flash",
                    contents=flash_prompt,
                    config=genai.types.GenerateContentConfig(
                        temperature=0.7,
                        max_output_tokens=2000,  # Increased for complete responses
                        safety_settings=[
                            genai.types.SafetySetting(
                                category="HARM_CATEGORY_DANGEROUS_CONTENT",
                                threshold="BLOCK_NONE"
                            ),
                            genai.types.SafetySetting(
                                category="HARM_CATEGORY_HARASSMENT",
                                threshold="BLOCK_NONE"
                            ),
                            genai.types.SafetySetting(
                                category="HARM_CATEGORY_HATE_SPEECH",
                                threshold="BLOCK_NONE"
                            ),
                            genai.types.SafetySetting(
                                category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                                threshold="BLOCK_NONE"
                            ),
                        ]
                    )
                )

                # Extract response text
                flash_text = None
                if hasattr(flash_response, 'text') and flash_response.text:
                    flash_text = flash_response.text.strip()
                elif hasattr(flash_response, 'candidates') and len(flash_response.candidates) > 0:
                    candidate = flash_response.candidates[0]
                    if hasattr(candidate, 'content') and candidate.content:
                        if hasattr(candidate.content, 'parts') and candidate.content.parts:
                            for part in candidate.content.parts:
                                if hasattr(part, 'text') and part.text:
                                    flash_text = part.text.strip()
                                    break

                if flash_text:
                    logger.info("Successfully generated response with Gemini Flash fallback")
                    return {
                        "success": True,
                        "intent": "GENERAL",
                        "response": flash_text,
                        "source": "gemini_flash_fallback"
                    }
            except Exception as flash_error:
                logger.error(f"Gemini Flash fallback also failed: {str(flash_error)}", exc_info=True)

            # Final fallback if both models fail
            return {
                "success": False,
                "error": str(e),
                "response": "I'm having trouble generating a response right now. Please try again in a moment or rephrase your question."
            }

