#!/usr/bin/env python3
"""
Export predefined Q&A database to Excel
Extracts semantic matching questions and answers from GeneralQAHandler
"""
import pandas as pd
from datetime import datetime
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.general_qa import GeneralQAHandler

def export_qa_to_excel():
    """Export all predefined Q&A to Excel with multiple sheets"""
    
    print("=" * 80)
    print("📊 Exporting Predefined Q&A Database to Excel")
    print("=" * 80)
    print()
    
    # Initialize handler to get semantic responses
    print("📦 Loading GeneralQAHandler...")
    handler = GeneralQAHandler()
    print("✅ Handler loaded!")
    print()
    
    # Extract semantic responses
    semantic_data = []
    
    for category, data in handler.quick_responses_semantic.items():
        reference_questions = data["reference_questions"]
        response = data["response"]
        threshold = data.get("threshold", 0.70)
        
        # Split response and follow-up
        if "FOLLOW_UP:" in response:
            parts = response.split("FOLLOW_UP:", 1)
            main_response = parts[0].strip()
            follow_up = parts[1].strip()
        else:
            main_response = response
            follow_up = ""
        
        # Check if response has flip cards
        has_flip_cards = "<div class=\"flip-card\">" in main_response or "flip-grid" in main_response
        
        # Extract flip card content if present
        flip_card_count = main_response.count("<div class=\"flip-card\">")
        
        # Separate main text from flip cards
        if has_flip_cards:
            # Get text before flip cards (usually the main explanation)
            if "### Practical Examples" in main_response:
                main_text = main_response.split("### Practical Examples")[0].strip()
                flip_cards_section = main_response.split("### Practical Examples")[1] if len(main_response.split("### Practical Examples")) > 1 else ""
            elif "<style>" in main_response:
                main_text = main_response.split("<style>")[0].strip()
                flip_cards_section = "Has flip cards (see full response)"
            else:
                main_text = main_response
                flip_cards_section = "Has flip cards (see full response)"
        else:
            main_text = main_response
            flip_cards_section = "No flip cards"
        
        # Add a row for each reference question
        for idx, question in enumerate(reference_questions):
            semantic_data.append({
                "Category": category,
                "Category_Display": category.replace("_", " ").title(),
                "Question_Variant": f"Variant {idx + 1}",
                "Question": question,
                "Main_Response": main_text,
                "Has_Flip_Cards": "Yes" if has_flip_cards else "No",
                "Flip_Card_Count": flip_card_count,
                "Flip_Cards_Section": flip_cards_section[:200] + "..." if len(flip_cards_section) > 200 else flip_cards_section,
                "Full_Response": main_response,
                "Follow_Up_Question": follow_up,
                "Follow_Up_Predefined": "Yes (Predefined)" if follow_up else "No follow-up",
                "Threshold": threshold,
                "Matching_Type": "Semantic (AI-powered)",
                "Response_Source": "Quick Response (Instant)",
                "Response_Length_Chars": len(main_response),
                "Response_Length_Words": len(main_response.split())
            })
    
    # Create DataFrame
    df_semantic = pd.DataFrame(semantic_data)
    
    # Create summary statistics
    flip_card_responses = len(df_semantic[df_semantic['Has_Flip_Cards'] == 'Yes'])
    predefined_followups = len(df_semantic[df_semantic['Follow_Up_Predefined'].str.startswith('Yes', na=False)])
    
    summary_data = {
        "Metric": [
            "Total Categories",
            "Total Question Variants",
            "Average Questions per Category",
            "Average Response Length (words)",
            "Responses with Flip Cards",
            "Total Predefined Follow-ups",
            "Follow-up Coverage",
            "Average Threshold",
            "Most Common Threshold",
            "Categories with High Threshold (>0.70)",
            "Categories with Standard Threshold (0.70)",
            "Categories with Lower Threshold (<0.70)",
            "Export Date & Time"
        ],
        "Value": [
            df_semantic['Category'].nunique(),
            len(df_semantic),
            f"{len(df_semantic) / df_semantic['Category'].nunique():.1f}",
            f"{df_semantic['Response_Length_Words'].mean():.0f} words",
            f"{flip_card_responses} ({flip_card_responses / len(df_semantic) * 100:.1f}%)",
            f"{predefined_followups} ({predefined_followups / len(df_semantic) * 100:.1f}%)",
            f"{df_semantic['Category'][df_semantic['Follow_Up_Question'] != ''].nunique()} / {df_semantic['Category'].nunique()} categories",
            f"{df_semantic['Threshold'].mean():.3f}",
            df_semantic['Threshold'].mode()[0] if len(df_semantic) > 0 else 0,
            len(df_semantic[df_semantic['Threshold'] > 0.70]['Category'].unique()),
            len(df_semantic[df_semantic['Threshold'] == 0.70]['Category'].unique()),
            len(df_semantic[df_semantic['Threshold'] < 0.70]['Category'].unique()),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ]
    }
    df_summary = pd.DataFrame(summary_data)
    
    # Category breakdown
    category_stats = df_semantic.groupby('Category').agg({
        'Question': 'count',
        'Response_Length_Words': 'first',
        'Threshold': 'first',
        'Category_Display': 'first'
    }).reset_index()
    category_stats.columns = ['Category_ID', 'Question_Variants', 'Response_Length_Words', 'Threshold', 'Category_Name']
    category_stats = category_stats.sort_values('Question_Variants', ascending=False)
    
    # Sample questions per category
    sample_questions = []
    for category in df_semantic['Category'].unique():
        cat_data = df_semantic[df_semantic['Category'] == category]
        sample_questions.append({
            'Category': cat_data.iloc[0]['Category_Display'],
            'Sample_Question_1': cat_data.iloc[0]['Question'] if len(cat_data) > 0 else '',
            'Sample_Question_2': cat_data.iloc[1]['Question'] if len(cat_data) > 1 else '',
            'Sample_Question_3': cat_data.iloc[2]['Question'] if len(cat_data) > 2 else '',
            'Total_Variants': len(cat_data),
            'Has_Flip_Cards': cat_data.iloc[0]['Has_Flip_Cards'] if len(cat_data) > 0 else 'No',
            'Has_Follow_Up': 'Yes' if cat_data.iloc[0]['Follow_Up_Question'] else 'No',
            'Response_Preview': cat_data.iloc[0]['Main_Response'][:100] + '...' if len(cat_data) > 0 else ''
        })
    df_samples = pd.DataFrame(sample_questions)
    
    # Create Excel file
    output_file = f"predefined_qa_database_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    print(f"📝 Writing to Excel file: {output_file}")
    
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # Sheet 1: Full Q&A Database
        df_semantic.to_excel(writer, sheet_name='All Questions & Answers', index=False)
        worksheet = writer.sheets['All Questions & Answers']
        
        # Auto-size columns
        for idx, col in enumerate(df_semantic.columns):
            max_len = max(
                df_semantic[col].astype(str).map(len).max(),
                len(col)
            ) + 2
            # Limit column width
            max_len = min(max_len, 50)
            worksheet.column_dimensions[chr(65 + idx)].width = max_len
        
        # Freeze header
        worksheet.freeze_panes = 'A2'
        
        # Sheet 2: Summary Statistics
        df_summary.to_excel(writer, sheet_name='Summary Statistics', index=False)
        summary_worksheet = writer.sheets['Summary Statistics']
        
        for idx, col in enumerate(df_summary.columns):
            max_len = max(
                df_summary[col].astype(str).map(len).max(),
                len(col)
            ) + 2
            summary_worksheet.column_dimensions[chr(65 + idx)].width = max_len
        
        # Sheet 3: Category Breakdown
        category_stats.to_excel(writer, sheet_name='Category Breakdown', index=False)
        cat_worksheet = writer.sheets['Category Breakdown']
        
        for idx, col in enumerate(category_stats.columns):
            max_len = max(
                category_stats[col].astype(str).map(len).max(),
                len(col)
            ) + 2
            cat_worksheet.column_dimensions[chr(65 + idx)].width = max_len
        
        # Sheet 4: Sample Questions
        df_samples.to_excel(writer, sheet_name='Sample Questions', index=False)
        sample_worksheet = writer.sheets['Sample Questions']
        
        for idx, col in enumerate(df_samples.columns):
            if 'Response_Preview' in col:
                sample_worksheet.column_dimensions[chr(65 + idx)].width = 50
            else:
                max_len = max(
                    df_samples[col].astype(str).map(len).max(),
                    len(col)
                ) + 2
                max_len = min(max_len, 40)
                sample_worksheet.column_dimensions[chr(65 + idx)].width = max_len
    
    print()
    print("✅ Export complete!")
    print()
    print("📊 Statistics:")
    print(f"   Total Categories: {df_semantic['Category'].nunique()}")
    print(f"   Total Question Variants: {len(df_semantic)}")
    print(f"   Average Questions per Category: {len(df_semantic) / df_semantic['Category'].nunique():.1f}")
    print()
    print("📁 File saved as:", output_file)
    print()
    
    # Show category breakdown
    print("📋 Categories:")
    for idx, row in category_stats.iterrows():
        print(f"   {idx+1}. {row['Category_Name']}: {row['Question_Variants']} variants (threshold: {row['Threshold']})")
    
    print()
    print("=" * 80)
    
    return output_file

if __name__ == "__main__":
    try:
        output_file = export_qa_to_excel()
        print(f"\n🎉 Success! Open '{output_file}' to view the Q&A database.\n")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)

