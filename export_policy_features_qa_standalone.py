#!/usr/bin/env python3
"""
Standalone Export for Policy Features Q&A
Generates Excel file with all predefined Q&A for Must Have, Good to Have, and Add-on features.
"""
import pandas as pd
from datetime import datetime
import re

# Policy Features Categorization (from ui/src/App.js)
POLICY_FEATURES = {
    "Must Have": [
        "Claim Settlement Ratio",
        "Hospital Network",
        "Room Rent",
        "Copayment",
        "Restoration Benefit",
        "Post Hospitalisation Coverage"
    ],
    "Good to Have": [
        "Waiting Period",
        "No Claim Bonus",
        "Disease Sub limits",
        "Alternate Treatment Coverage",
        "Maternity Care",
        "Newborn Care",
        "Health Checkups"
    ],
    "Add On": [
        "Domiciliary",
        "Outpatient Department",
        "Lifelong Renewal",
        "Critical Illness Rider",
        "Accident & Disability Rider"
    ]
}

# Complete Q&A Data (from backend/general_qa.py)
POLICY_FEATURES_QA = {
    # Must Have Features
    "Claim Settlement Ratio": {
        "category": "Must Have",
        "reference_questions": [
            "What is claim settlement ratio", "What is CSR", "Explain claim settlement ratio",
            "Claim settlement ratio meaning", "What does CSR mean",
            "Tell me about claim settlement ratio"
        ],
        "response": "**Claim Settlement Ratio (CSR)** is the percentage of claims approved by an insurance company. It shows **how reliable an insurer is** in settling claims. For example, 95% CSR means 95 out of 100 claims approved. **Always look for CSR above 90%** before buying for better reliability and peace of mind during emergencies.\n\nFOLLOW_UP: Would you like to see policies with high claim settlement ratios?",
        "threshold": 0.70
    },
    "Hospital Network": {
        "category": "Must Have",
        "reference_questions": [
            "What is hospital network", "Explain hospital network", "Hospital network meaning",
            "What does hospital network mean", "Tell me about network hospitals",
            "Cashless hospitals", "What are network hospitals"
        ],
        "response": "**Hospital Network** refers to hospitals empaneled with your insurance company for **cashless treatment**. At network hospitals, the insurer settles bills directly; you don't pay upfront. At non-network hospitals, you pay first and claim reimbursement later. **Larger network means more convenience**. Look for **5,000+ network hospitals** for good coverage.\n\nFOLLOW_UP: Do you prefer cashless treatment or are you okay with reimbursement?",
        "threshold": 0.70
    },
    "Room Rent": {
        "category": "Must Have",
        "reference_questions": [
            "What is room rent", "Explain room rent", "Room rent meaning",
            "What does room rent limit mean", "Tell me about room rent limits",
            "Hospital room charges", "Room rent cap"
        ],
        "response": "**Room Rent** limits define the maximum daily amount insurer pays for your hospital room. If you exceed this limit, **proportionate deduction** applies to your entire claim. Example: If limit is ₹2,000/day but you use ₹3,000 room (50% higher), entire claim reduces by 33%. **Always choose policies with no room rent limit** or very high limits (2% of SI or above).\n\nFOLLOW_UP: Would you like to see policies with no room rent restrictions?",
        "threshold": 0.70
    },
    "Copayment": {
        "category": "Must Have",
        "reference_questions": [
            "What is copayment", "What is co-payment", "Explain copayment",
            "Tell me about copayment", "What does copayment mean",
            "Co payment meaning", "Define copayment"
        ],
        "response": "**Co-payment** is the percentage of medical expenses you pay from your own pocket, even after insurance kicks in. It's **cost-sharing** between you and the insurer. For example, with 20% co-payment on a ₹1 lakh bill, you pay ₹20,000 and insurance covers ₹80,000. **Lower co-payment means better coverage** but usually higher premiums.\n\nFOLLOW_UP: Are you looking for policies with low or zero co-payment?",
        "threshold": 0.70
    },
    "Restoration Benefit": {
        "category": "Must Have",
        "reference_questions": [
            "What is restoration benefit", "Explain restoration benefit", "Restoration meaning",
            "What does restoration benefit mean", "Tell me about sum insured restoration",
            "Refill of sum insured", "Restoration of coverage"
        ],
        "response": "**Restoration Benefit** automatically **restores your sum insured** if it gets exhausted during the policy year. Example: With ₹5 lakh SI and 100% restoration, if first claim uses ₹4 lakh, you still have ₹5 lakh available for future claims. Look for **100% restoration** (some policies offer unlimited restoration). It's a **must-have safety net** for multiple hospitalizations.\n\nFOLLOW_UP: How many times have you needed hospitalization in a year?",
        "threshold": 0.70
    },
    "Post Hospitalisation Coverage": {
        "category": "Must Have",
        "reference_questions": [
            "What is pre post hospitalization", "Explain pre hospitalization", "Post hospitalization meaning",
            "Pre and post hospitalization coverage", "Tell me about pre post hospitalization",
            "Medical expenses before hospitalization", "Expenses after discharge"
        ],
        "response": "**Pre-Hospitalization Coverage** pays for medical expenses (tests, consultations, medicines) before admission. **Post-Hospitalization Coverage** pays for expenses after discharge (follow-ups, medicines, rehab). Standard coverage is **30-60 days Pre + 60-90 days Post**. Better policies offer **60-90 days Pre + 180-365 days Post**. Essential for recovery costs and diagnostics.\n\nFOLLOW_UP: Have you considered the costs of post-discharge care in your budget?",
        "threshold": 0.70
    },
    
    # Good to Have Features
    "Waiting Period": {
        "category": "Good to Have",
        "reference_questions": [
            "What is waiting period", "Explain waiting period", "Waiting period meaning",
            "What does waiting period mean", "Tell me about waiting period",
            "When does coverage start"
        ],
        "response": "**Waiting Period** is the time you must wait after buying a policy before certain benefits become active. **Three types**: Initial (30 days), Specific diseases (2-4 years), and Pre-existing conditions (2-4 years). It's a **cooling off period** before full coverage starts, so shorter waiting periods are better.\n\nFOLLOW_UP: Do you have any pre-existing conditions to consider?",
        "threshold": 0.70
    },
    "No Claim Bonus": {
        "category": "Good to Have",
        "reference_questions": [
            "What is no claim bonus", "Explain no claim bonus", "No claim bonus meaning",
            "What does NCB mean", "Tell me about no claim bonus",
            "Bonus for not claiming", "NCB in health insurance"
        ],
        "response": "**No Claim Bonus (NCB)** rewards you for not filing claims by **increasing your sum insured** every claim-free year. Typical: **10-50% increase per year** up to 100-200% of base SI. Example: ₹5 lakh policy with 50% NCB becomes ₹7.5 lakh after 1 year, ₹10 lakh after 2 years (no claims). **Supercharge your coverage without extra premium**.\n\nFOLLOW_UP: How important is premium affordability versus coverage for you?",
        "threshold": 0.70
    },
    "Disease Sub limits": {
        "category": "Good to Have",
        "reference_questions": [
            "What are disease sub limits", "Explain disease sub limits", "Disease sub limits meaning",
            "What does sub limit mean", "Tell me about disease sub limits",
            "Capping on diseases", "Disease wise limits"
        ],
        "response": "**Disease Sub-Limits** cap the maximum amount insurer pays for specific diseases (e.g., cataract: ₹40,000, knee replacement: ₹2 lakh), even if your SI is higher. These limits force **high out-of-pocket expenses** for expensive treatments. **Always prefer policies with zero disease sub-limits** or at least high limits (50-100% of SI).\n\nFOLLOW_UP: Do you have any specific health conditions that might need expensive treatment?",
        "threshold": 0.70
    },
    "Alternate Treatment Coverage": {
        "category": "Good to Have",
        "reference_questions": [
            "What is alternate treatment coverage", "Explain alternate treatment", "AYUSH coverage meaning",
            "What does alternate treatment mean", "Tell me about AYUSH coverage",
            "Ayurveda coverage", "Homeopathy insurance"
        ],
        "response": "**Alternate Treatment Coverage** includes **AYUSH** (Ayurveda, Yoga, Unani, Siddha, Homeopathy) treatments in addition to allopathy. Many policies now cover AYUSH treatments up to full SI at empaneled centers. Growing trend as alternative medicine gains acceptance. Look for policies with **AYUSH coverage at par with allopathy** (no separate sub-limits).\n\nFOLLOW_UP: Do you prefer alternative medicine treatments like Ayurveda or Homeopathy?",
        "threshold": 0.70
    },
    "Maternity Care": {
        "category": "Good to Have",
        "reference_questions": [
            "What is maternity coverage", "Explain maternity care", "Maternity benefits meaning",
            "What does maternity coverage mean", "Tell me about maternity benefits",
            "Pregnancy coverage", "Delivery expenses coverage"
        ],
        "response": "**Maternity Coverage** pays for **pregnancy, delivery, and newborn baby expenses**. Includes normal/C-section delivery, pre-natal, post-natal care, and complications. Standard waiting period: **9 months to 4 years**. Coverage: **₹50,000 to full SI**. Essential for couples planning a family. Check for **lower waiting periods** (9-24 months) and **higher maternity limits**.\n\nFOLLOW_UP: Are you planning to start or expand your family soon?",
        "threshold": 0.70
    },
    "Newborn Care": {
        "category": "Good to Have",
        "reference_questions": [
            "What is newborn coverage", "Explain newborn care", "Newborn baby coverage meaning",
            "What does newborn care mean", "Tell me about baby coverage",
            "New baby insurance", "Infant coverage"
        ],
        "response": "**Newborn Care** covers your baby from birth, including **vaccinations, congenital conditions, and neonatal ICU**. Best policies cover baby **from Day 1** with no waiting period. Standard coverage: **₹50,000 to full SI**. Baby gets automatically covered for **90 days**, then must be added as member. Essential if planning maternity, as NICU costs can exceed ₹5 lakhs.\n\nFOLLOW_UP: Are you looking for comprehensive maternity and newborn coverage?",
        "threshold": 0.70
    },
    "Health Checkups": {
        "category": "Good to Have",
        "reference_questions": [
            "What are health checkups", "Explain health checkup benefit", "Preventive health checkup meaning",
            "What does health checkup coverage mean", "Tell me about annual health checkup",
            "Free health checkup", "Preventive checkup benefit"
        ],
        "response": "**Health Checkup** benefit provides **annual preventive health screening** (blood tests, X-ray, ECG, etc.) at no extra cost. Standard coverage: **₹500-5,000 per year**. Frequency: **Annual or every 2 years**. Helps detect diseases early, reduces claim rejections, and qualifies you for **NCB**. Choose policies with **higher health checkup limits** (₹3,000+) and annual frequency.\n\nFOLLOW_UP: When was your last comprehensive health checkup?",
        "threshold": 0.70
    },
    
    # Add-on Features
    "Domiciliary": {
        "category": "Add On",
        "reference_questions": [
            "What is domiciliary treatment", "Explain domiciliary care", "Home treatment meaning",
            "What does domiciliary mean", "Tell me about domiciliary hospitalization",
            "Treatment at home", "Home hospitalization"
        ],
        "response": "**Domiciliary Treatment** covers medical treatment taken **at home instead of hospital** when hospitalization is not feasible (illness severity, lack of beds, doctor's advice). Minimum requirement: **Treatment duration > 3 days**. Coverage: Up to SI. Saves hospital costs and provides **home comfort**. Rare but valuable during pandemics or for bedridden patients.\n\nFOLLOW_UP: Do you or your family have any chronic conditions requiring frequent home care?",
        "threshold": 0.70
    },
    "Outpatient Department": {
        "category": "Add On",
        "reference_questions": [
            "What is OPD coverage", "Explain OPD", "Outpatient department meaning",
            "What does OPD mean", "Tell me about OPD benefits",
            "Doctor consultation coverage", "OPD expenses"
        ],
        "response": "**OPD (Outpatient Department) Coverage** pays for **doctor consultations, diagnostics, and medicines** without hospitalization. Standard coverage: **₹3,000-10,000 per year**. Includes GP visits, specialist consultations, pharmacy bills, and tests. Premium feature that covers **80% of actual medical expenses** (most are OPD). Look for higher OPD limits and no per-visit caps.\n\nFOLLOW_UP: How often do you visit doctors for consultations and medicines annually?",
        "threshold": 0.70
    },
    "Lifelong Renewal": {
        "category": "Add On",
        "reference_questions": [
            "What is lifelong renewal", "Explain lifelong renewability", "Lifetime renewal meaning",
            "What does lifelong renewal mean", "Tell me about lifetime coverage",
            "Policy renewal after 65", "Coverage in old age"
        ],
        "response": "**Lifelong Renewal** guarantees you can **renew your policy forever**, even after 65-80 years when health issues arise. Some policies have **renewal age caps** (60-65 years), forcing you to find new insurance at higher premiums. **Always choose lifelong renewability** as healthcare needs increase with age. Essential for long-term financial security.\n\nFOLLOW_UP: Are you looking for insurance that covers you into retirement and old age?",
        "threshold": 0.70
    },
    "Critical Illness Rider": {
        "category": "Add On",
        "reference_questions": [
            "What is critical illness rider", "Explain critical illness coverage", "CI rider meaning",
            "What does critical illness rider mean", "Tell me about critical illness benefit",
            "Cancer coverage", "Heart attack insurance"
        ],
        "response": "**Critical Illness Rider** provides **lump sum payout** (₹5-50 lakhs) on diagnosis of specified critical illnesses like cancer, heart attack, stroke, kidney failure, paralysis. Amount paid **in addition to base SI**. Helps cover treatment costs, income loss, lifestyle changes. Typical: **15-25 critical illnesses covered**. Optional add-on with extra premium (15-20% more).\n\nFOLLOW_UP: Do you have a family history of critical illnesses like cancer or heart disease?",
        "threshold": 0.70
    },
    "Accident & Disability Rider": {
        "category": "Add On",
        "reference_questions": [
            "What is accident disability rider", "Explain accident rider", "Personal accident coverage meaning",
            "What does accident disability rider mean", "Tell me about accident insurance",
            "Accidental death coverage", "Disability insurance"
        ],
        "response": "**Accident & Disability Rider** provides **financial protection** for accidental death, permanent/temporary disability. Coverage: **₹1-25 lakhs**. Pays for medical costs, income loss, rehabilitation. Includes road accidents, burns, falls, fractures. Optional add-on with minimal premium (₹200-500/year). Especially important for **active lifestyles, two-wheeler riders, and frequent travelers**.\n\nFOLLOW_UP: Do you commute daily or engage in activities with higher accident risks?",
        "threshold": 0.70
    },
}

def export_policy_features_qa():
    """Export policy features Q&A to Excel"""
    print("="*80)
    print("📊 Exporting Policy Features Q&A to Excel")
    print("="*80)
    
    # Collect all Q&A data
    feature_data = []
    
    for feature_name, qa_data in POLICY_FEATURES_QA.items():
        category = qa_data["category"]
        reference_questions = qa_data["reference_questions"]
        response = qa_data["response"]
        threshold = qa_data["threshold"]
        
        # Extract main response and follow-up
        follow_up_match = re.search(r"FOLLOW_UP:(.*)", response, re.DOTALL)
        if follow_up_match:
            main_response = response.split("FOLLOW_UP:")[0].strip()
            follow_up = follow_up_match.group(1).strip()
        else:
            main_response = response
            follow_up = ""
        
        # Count key terms
        bolded_terms = len(re.findall(r'\*\*(.*?)\*\*', main_response))
        examples_count = main_response.lower().count('example:')
        
        # Add row for each reference question
        for idx, question in enumerate(reference_questions):
            feature_data.append({
                "Category": category,
                "Feature_Name": feature_name,
                "Question_Variant": f"Variant {idx + 1}",
                "Question": question,
                "Main_Response": main_response,
                "Response_Length_Words": len(main_response.split()),
                "Response_Length_Chars": len(main_response),
                "Bolded_Terms_Count": bolded_terms,
                "Examples_Count": examples_count,
                "Follow_Up_Question": follow_up,
                "Follow_Up_Type": "Predefined",
                "Full_Response": response,
                "Threshold": threshold,
                "Matching_Type": "Semantic (AI-powered)",
                "Response_Source": "Quick Response (Instant)",
                "Total_Question_Variants": len(reference_questions)
            })
    
    df_features = pd.DataFrame(feature_data)
    
    # Summary by category
    summary_data = []
    for category_name in ["Must Have", "Good to Have", "Add On"]:
        cat_data = df_features[df_features['Category'] == category_name]
        summary_data.append({
            "Category": category_name,
            "Total_Features": len(POLICY_FEATURES[category_name]),
            "Features_With_QA": len(cat_data['Feature_Name'].unique()),
            "Total_Questions": len(cat_data),
            "Avg_Questions_Per_Feature": f"{len(cat_data) / len(cat_data['Feature_Name'].unique()):.1f}" if len(cat_data) > 0 else "0",
            "Avg_Response_Length": f"{cat_data['Response_Length_Words'].mean():.0f} words" if len(cat_data) > 0 else "N/A",
            "All_Have_Follow_Ups": "Yes ✅" if cat_data['Follow_Up_Question'].notna().all() else "No ❌"
        })
    
    df_summary = pd.DataFrame(summary_data)
    
    # Feature breakdown
    feature_breakdown = []
    for category_name, features in POLICY_FEATURES.items():
        for feature_name in features:
            feature_rows = df_features[df_features['Feature_Name'] == feature_name]
            if len(feature_rows) > 0:
                feature_breakdown.append({
                    "Category": category_name,
                    "Feature": feature_name,
                    "Question_Variants": len(feature_rows),
                    "Sample_Question_1": feature_rows.iloc[0]['Question'] if len(feature_rows) > 0 else "",
                    "Sample_Question_2": feature_rows.iloc[1]['Question'] if len(feature_rows) > 1 else "",
                    "Sample_Question_3": feature_rows.iloc[2]['Question'] if len(feature_rows) > 2 else "",
                    "Response_Preview": feature_rows.iloc[0]['Main_Response'][:150] + "..." if len(feature_rows) > 0 else "",
                    "Has_Follow_Up": "Yes" if feature_rows.iloc[0]['Follow_Up_Question'] else "No",
                    "Threshold": feature_rows.iloc[0]['Threshold'],
                    "Status": "✅ Complete"
                })
            else:
                feature_breakdown.append({
                    "Category": category_name,
                    "Feature": feature_name,
                    "Question_Variants": 0,
                    "Sample_Question_1": "",
                    "Sample_Question_2": "",
                    "Sample_Question_3": "",
                    "Response_Preview": "",
                    "Has_Follow_Up": "N/A",
                    "Threshold": "N/A",
                    "Status": "❌ Missing Q&A"
                })
    
    df_breakdown = pd.DataFrame(feature_breakdown)
    
    # Overall statistics
    overall_stats = {
        "Metric": [
            "Total Policy Features",
            "Features with Q&A",
            "Features Missing Q&A",
            "Total Question Variants",
            "Average Questions per Feature",
            "Average Response Length",
            "Features with Follow-ups",
            "Must Have Features",
            "Good to Have Features",
            "Add-on Features",
            "Export Date & Time"
        ],
        "Value": [
            sum(len(f) for f in POLICY_FEATURES.values()),
            len(df_features['Feature_Name'].unique()),
            sum(len(f) for f in POLICY_FEATURES.values()) - len(df_features['Feature_Name'].unique()),
            len(df_features),
            f"{len(df_features) / len(df_features['Feature_Name'].unique()):.1f}",
            f"{df_features['Response_Length_Words'].mean():.0f} words",
            f"{len(df_features[df_features['Follow_Up_Question'] != ''])} / {len(df_features['Feature_Name'].unique())}",
            f"{len(POLICY_FEATURES['Must Have'])} features",
            f"{len(POLICY_FEATURES['Good to Have'])} features",
            f"{len(POLICY_FEATURES['Add On'])} features",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ]
    }
    df_overall = pd.DataFrame(overall_stats)
    
    # Create Excel file
    output_file = f"policy_features_qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    print(f"📝 Writing to Excel file: {output_file}")
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df_features.to_excel(writer, sheet_name='All Q&A', index=False)
        df_breakdown.to_excel(writer, sheet_name='Feature Breakdown', index=False)
        df_summary.to_excel(writer, sheet_name='Category Summary', index=False)
        df_overall.to_excel(writer, sheet_name='Overall Statistics', index=False)
        
        # Auto-size columns
        for sheet_name in writer.sheets:
            worksheet = writer.sheets[sheet_name]
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 80)
                worksheet.column_dimensions[column_letter].width = adjusted_width
    
    print("✅ Export complete!")
    print(f"\n📊 Summary:")
    print(f"   Total Features: {sum(len(f) for f in POLICY_FEATURES.values())}")
    print(f"   Features with Q&A: {len(df_features['Feature_Name'].unique())}")
    print(f"   Total Question Variants: {len(df_features)}")
    
    print(f"\n📋 Category Breakdown:")
    for _, row in df_summary.iterrows():
        print(f"   {row['Category']}: {row['Features_With_QA']}/{row['Total_Features']} features, {row['Total_Questions']} questions")
    
    print("="*80)
    print(f"\n📁 File saved as: {output_file}")
    print(f"\n🎉 Success! Open '{output_file}' to view the complete Q&A database.\n")
    
    return output_file

if __name__ == "__main__":
    export_policy_features_qa()



















