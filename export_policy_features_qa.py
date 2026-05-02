#!/usr/bin/env python3
"""
Export Policy Features Q&A to Excel
Generates comprehensive Excel file showing all predefined questions and answers
for Must Have, Good to Have, and Add-on policy features.
"""
import pandas as pd
from datetime import datetime
import logging
import re
from backend.general_qa import GeneralQAHandler

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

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

# Mapping from display names to internal category keys
FEATURE_TO_CATEGORY = {
    "claim_settlement_ratio": ("Must Have", "Claim Settlement Ratio"),
    "hospital_network": ("Must Have", "Hospital Network"),
    "room_rent": ("Must Have", "Room Rent"),
    "copayment": ("Must Have", "Copayment"),
    "restoration_benefit": ("Must Have", "Restoration Benefit"),
    "pre_post_hospitalization": ("Must Have", "Post Hospitalisation Coverage"),
    
    "waiting_period": ("Good to Have", "Waiting Period"),
    "no_claim_bonus": ("Good to Have", "No Claim Bonus"),
    "disease_sub_limits": ("Good to Have", "Disease Sub limits"),
    "alternate_treatment": ("Good to Have", "Alternate Treatment Coverage"),
    "maternity_care": ("Good to Have", "Maternity Care"),
    "newborn_care": ("Good to Have", "Newborn Care"),
    "health_checkups": ("Good to Have", "Health Checkups"),
    
    "domiciliary": ("Add On", "Domiciliary"),
    "outpatient_department": ("Add On", "Outpatient Department"),
    "lifelong_renewal": ("Add On", "Lifelong Renewal"),
    "critical_illness": ("Add On", "Critical Illness Rider"),
    "accident_disability": ("Add On", "Accident & Disability Rider"),
}

def export_policy_features_qa():
    """
    Export all policy features Q&A to Excel with categorization
    """
    logger.info("="*80)
    logger.info("📊 Exporting Policy Features Q&A to Excel")
    logger.info("="*80)
    
    try:
        logger.info("📦 Loading GeneralQAHandler...")
        qa_handler = GeneralQAHandler()
        logger.info("✅ Handler loaded!")
    except Exception as e:
        logger.error(f"❌ Error loading GeneralQAHandler: {e}")
        return
    
    # Collect all policy feature Q&A
    feature_data = []
    found_features = set()
    
    for category_key, data in qa_handler.quick_responses_semantic.items():
        # Check if this category is a policy feature
        if category_key in FEATURE_TO_CATEGORY:
            category_name, feature_display_name = FEATURE_TO_CATEGORY[category_key]
            found_features.add(feature_display_name)
            
            reference_questions = data["reference_questions"]
            response = data["response"]
            threshold = data["threshold"]
            
            # Extract main response and follow-up
            follow_up_match = re.search(r"FOLLOW_UP:(.*)", response, re.DOTALL)
            if follow_up_match:
                main_response = response.split("FOLLOW_UP:")[0].strip()
                follow_up = follow_up_match.group(1).strip()
            else:
                main_response = response
                follow_up = ""
            
            # Count key terms in response
            bolded_terms = len(re.findall(r'\*\*(.*?)\*\*', main_response))
            examples_count = main_response.lower().count('example:')
            
            # Add a row for each reference question
            for idx, question in enumerate(reference_questions):
                feature_data.append({
                    "Category": category_name,
                    "Feature_Name": feature_display_name,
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
                    "Has_Flip_Cards": "No",
                    "Flip_Card_Count": 0,
                    "Total_Question_Variants": len(reference_questions)
                })
    
    # Identify missing features
    all_features = []
    for category_name, features in POLICY_FEATURES.items():
        all_features.extend([(category_name, f) for f in features])
    
    missing_features = []
    for category_name, feature_name in all_features:
        if feature_name not in found_features:
            missing_features.append({
                "Category": category_name,
                "Feature_Name": feature_name,
                "Status": "❌ MISSING Q&A"
            })
    
    # Create DataFrames
    df_features = pd.DataFrame(feature_data)
    
    # Summary statistics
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
    
    # Feature-wise breakdown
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
            len(missing_features),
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
    
    logger.info(f"📝 Writing to Excel file: {output_file}")
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Write all sheets
        df_features.to_excel(writer, sheet_name='All Q&A', index=False)
        df_breakdown.to_excel(writer, sheet_name='Feature Breakdown', index=False)
        df_summary.to_excel(writer, sheet_name='Category Summary', index=False)
        df_overall.to_excel(writer, sheet_name='Overall Statistics', index=False)
        
        # Auto-size columns for readability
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
    
    logger.info("✅ Export complete!")
    logger.info(f"\n📊 Summary:")
    logger.info(f"   Total Features: {sum(len(f) for f in POLICY_FEATURES.values())}")
    logger.info(f"   Features with Q&A: {len(df_features['Feature_Name'].unique())}")
    logger.info(f"   Total Question Variants: {len(df_features)}")
    logger.info(f"   Missing Features: {len(missing_features)}")
    
    logger.info(f"\n📋 Category Breakdown:")
    for _, row in df_summary.iterrows():
        logger.info(f"   {row['Category']}: {row['Features_With_QA']}/{row['Total_Features']} features, {row['Total_Questions']} questions")
    
    if missing_features:
        logger.warning(f"\n⚠️  Missing Q&A for {len(missing_features)} features:")
        for missing in missing_features:
            logger.warning(f"   - {missing['Category']}: {missing['Feature_Name']}")
    else:
        logger.info(f"\n🎉 All policy features have Q&A!")
    
    logger.info("="*80)
    logger.info(f"\n📁 File saved as: {output_file}")
    logger.info(f"\n🎉 Success! Open '{output_file}' to view the complete Q&A database.\n")
    
    return output_file

if __name__ == "__main__":
    export_policy_features_qa()



















