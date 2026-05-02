"""
Export all policies from database to Excel file
"""
import sqlite3
import pandas as pd
from datetime import datetime
import json
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import PolicyDatabase

def export_policies_to_excel(output_file='policies_export.xlsx'):
    """Export all policies with their features to an Excel file"""
    
    print("Connecting to database...")
    db = PolicyDatabase()
    conn = sqlite3.connect(db.db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Query to get all policies with their features
    query = """
        SELECT 
            p.id,
            p.provider_name,
            p.plan_name,
            p.policy_category,
            p.product_uin,
            p.claim_settlement_ratio,
            p.solvency_ratio,
            p.network_hospitals_count,
            p.sum_insured_options,
            p.payment_modes,
            p.base_premium,
            p.is_tax_benefit_eligible,
            p.room_rent_limit_type,
            p.room_rent_description,
            p.icu_limit_type,
            p.icu_description,
            p.pre_hospitalization_days,
            p.post_hospitalization_days,
            p.daycare_covered,
            p.ambulance_covered,
            p.ambulance_limit,
            p.no_claim_bonus_available,
            p.restoration_benefit_available,
            p.maternity_covered,
            p.maternity_waiting_period,
            p.waiting_period_initial,
            p.waiting_period_specific_ailments,
            p.waiting_period_pre_existing,
            p.co_payment_applicable,
            p.co_payment_details,
            pf.hospital_network,
            pf.room_rent as pf_room_rent,
            pf.copayment as pf_copayment,
            pf.restoration_benefit as pf_restoration_benefit,
            pf.pre_post_hospitalization_coverage,
            pf.waiting_period as pf_waiting_period,
            pf.no_claim_bonus as pf_no_claim_bonus,
            pf.disease_sub_limits,
            pf.alternate_treatment_coverage,
            pf.maternity_care,
            pf.newborn_care,
            pf.health_checkups,
            pf.domiciliary,
            pf.outpatient_department,
            pf.lifelong_renewal,
            pf.critical_illness_rider,
            pf.accident_disability_rider,
            pf.extraction_source,
            pf.confidence_score
        FROM policies p
        LEFT JOIN policy_features pf ON p.id = pf.policy_id
        ORDER BY p.provider_name, p.plan_name
    """
    
    print("Fetching policies from database...")
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    
    print(f"Found {len(rows)} policies")
    
    # Convert to list of dictionaries
    policies_data = []
    for row in rows:
        policy_dict = dict(row)
        
        # Parse JSON fields
        try:
            if policy_dict['sum_insured_options']:
                policy_dict['sum_insured_options'] = json.dumps(json.loads(policy_dict['sum_insured_options']))
        except:
            pass
        
        try:
            if policy_dict['payment_modes']:
                policy_dict['payment_modes'] = json.dumps(json.loads(policy_dict['payment_modes']))
        except:
            pass
        
        policies_data.append(policy_dict)
    
    # Create DataFrame
    df = pd.DataFrame(policies_data)
    
    # Reorder columns for better readability
    column_order = [
        'id',
        'provider_name',
        'plan_name',
        'policy_category',
        'product_uin',
        'claim_settlement_ratio',
        'network_hospitals_count',
        'solvency_ratio',
        'base_premium',
        'sum_insured_options',
        'payment_modes',
        'is_tax_benefit_eligible',
        'maternity_covered',
        'maternity_waiting_period',
        'daycare_covered',
        'ambulance_covered',
        'ambulance_limit',
        'no_claim_bonus_available',
        'restoration_benefit_available',
        'co_payment_applicable',
        'co_payment_details',
        'room_rent_limit_type',
        'room_rent_description',
        'icu_limit_type',
        'icu_description',
        'pre_hospitalization_days',
        'post_hospitalization_days',
        'waiting_period_initial',
        'waiting_period_specific_ailments',
        'waiting_period_pre_existing',
        'hospital_network',
        'pf_room_rent',
        'pf_copayment',
        'pf_restoration_benefit',
        'pre_post_hospitalization_coverage',
        'pf_waiting_period',
        'pf_no_claim_bonus',
        'disease_sub_limits',
        'alternate_treatment_coverage',
        'maternity_care',
        'newborn_care',
        'health_checkups',
        'domiciliary',
        'outpatient_department',
        'lifelong_renewal',
        'critical_illness_rider',
        'accident_disability_rider',
        'extraction_source',
        'confidence_score'
    ]
    
    # Reorder columns (only include columns that exist)
    existing_columns = [col for col in column_order if col in df.columns]
    df = df[existing_columns]
    
    # Rename columns for better readability in Excel
    column_names = {
        'id': 'Policy ID',
        'provider_name': 'Insurance Company',
        'plan_name': 'Plan Name',
        'policy_category': 'Policy Category',
        'product_uin': 'Product UIN',
        'claim_settlement_ratio': 'Claim Settlement Ratio (%)',
        'network_hospitals_count': 'Network Hospitals Count',
        'solvency_ratio': 'Solvency Ratio',
        'base_premium': 'Base Premium (₹)',
        'sum_insured_options': 'Sum Insured Options',
        'payment_modes': 'Payment Modes',
        'is_tax_benefit_eligible': 'Tax Benefit Eligible',
        'maternity_covered': 'Maternity Covered',
        'maternity_waiting_period': 'Maternity Waiting Period (months)',
        'daycare_covered': 'Daycare Covered',
        'ambulance_covered': 'Ambulance Covered',
        'ambulance_limit': 'Ambulance Limit (₹)',
        'no_claim_bonus_available': 'No Claim Bonus Available',
        'restoration_benefit_available': 'Restoration Benefit Available',
        'co_payment_applicable': 'Co-payment Applicable',
        'co_payment_details': 'Co-payment Details',
        'room_rent_limit_type': 'Room Rent Limit Type',
        'room_rent_description': 'Room Rent Description',
        'icu_limit_type': 'ICU Limit Type',
        'icu_description': 'ICU Description',
        'pre_hospitalization_days': 'Pre-Hospitalization Days',
        'post_hospitalization_days': 'Post-Hospitalization Days',
        'waiting_period_initial': 'Initial Waiting Period (days)',
        'waiting_period_specific_ailments': 'Waiting Period - Specific Ailments (years)',
        'waiting_period_pre_existing': 'Waiting Period - Pre-existing (years)',
        'hospital_network': 'Hospital Network Details',
        'pf_room_rent': 'Room Rent Details',
        'pf_copayment': 'Copayment Details',
        'pf_restoration_benefit': 'Restoration Benefit Details',
        'pre_post_hospitalization_coverage': 'Pre/Post Hospitalization Coverage',
        'pf_waiting_period': 'Waiting Period Details',
        'pf_no_claim_bonus': 'No Claim Bonus Details',
        'disease_sub_limits': 'Disease Sub-Limits',
        'alternate_treatment_coverage': 'Alternate Treatment Coverage',
        'maternity_care': 'Maternity Care Details',
        'newborn_care': 'Newborn Care',
        'health_checkups': 'Health Checkups',
        'domiciliary': 'Domiciliary Treatment',
        'outpatient_department': 'OPD Coverage',
        'lifelong_renewal': 'Lifelong Renewal',
        'critical_illness_rider': 'Critical Illness Rider',
        'accident_disability_rider': 'Accident/Disability Rider',
        'extraction_source': 'Data Source',
        'confidence_score': 'Data Confidence Score'
    }
    
    df.rename(columns=column_names, inplace=True)
    
    # Export to Excel with formatting
    print(f"Exporting to {output_file}...")
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='All Policies', index=False)
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['All Policies']
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)  # Cap at 50
            worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # Freeze first row (headers)
        worksheet.freeze_panes = 'A2'
        
        # Add filters to headers
        worksheet.auto_filter.ref = worksheet.dimensions
        
        # Create summary sheet
        summary_data = {
            'Metric': [
                'Total Policies',
                'Total Insurance Companies',
                'Average Claim Settlement Ratio',
                'Average Network Hospitals',
                'Policies with Maternity Coverage',
                'Policies with Daycare Coverage',
                'Policies with No Claim Bonus',
                'Policies with Restoration Benefit',
                'Export Date'
            ],
            'Value': [
                len(df),
                df['Insurance Company'].nunique(),
                f"{df['Claim Settlement Ratio (%)'].mean():.2f}%" if 'Claim Settlement Ratio (%)' in df.columns else 'N/A',
                f"{df['Network Hospitals Count'].mean():.0f}" if 'Network Hospitals Count' in df.columns else 'N/A',
                df['Maternity Covered'].sum() if 'Maternity Covered' in df.columns else 'N/A',
                df['Daycare Covered'].sum() if 'Daycare Covered' in df.columns else 'N/A',
                df['No Claim Bonus Available'].sum() if 'No Claim Bonus Available' in df.columns else 'N/A',
                df['Restoration Benefit Available'].sum() if 'Restoration Benefit Available' in df.columns else 'N/A',
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ]
        }
        
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        # Format summary sheet
        summary_worksheet = writer.sheets['Summary']
        for column in summary_worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = max_length + 2
            summary_worksheet.column_dimensions[column_letter].width = adjusted_width
    
    print(f"✅ Export complete! File saved as: {output_file}")
    print(f"   Total policies exported: {len(df)}")
    print(f"   Columns exported: {len(df.columns)}")
    
    return output_file

if __name__ == "__main__":
    # Generate filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f'policies_export_{timestamp}.xlsx'
    
    export_policies_to_excel(output_file)

