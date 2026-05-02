#!/usr/bin/env python3
"""
Script to add Razorpay initialization to backend/api.py
"""
import sys
import os

# Read the file
api_file = os.path.join(os.path.dirname(__file__), 'backend', 'api.py')

with open(api_file, 'r') as f:
    lines = f.readlines()

# Find the line with "from openpyxl import Workbook, load_workbook"
# Add "import razorpay" after it
import_added = False
init_added = False
new_lines = []

for i, line in enumerate(lines):
    new_lines.append(line)
    
    # Add import after openpyxl import
    if not import_added and 'from openpyxl import Workbook, load_workbook' in line:
        new_lines.append('import razorpay\n')
        import_added = True
        print(f"✓ Added 'import razorpay' after line {i+1}")
    
    # Add initialization after logger = logging.getLogger(__name__)
    if not init_added and 'logger = logging.getLogger(__name__)' in line:
        razorpay_init = '''
# Initialize Razorpay client with test keys
RAZORPAY_KEY_ID = "rzp_test_RjeCVxZUYk4BcY"
RAZORPAY_KEY_SECRET = "56K2d2tNfyyGI4rWFe1400uK"

try:
    razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
    logger.info("Razorpay client initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize Razorpay client: {e}")
    razorpay_client = None

'''
        new_lines.append(razorpay_init)
        init_added = True
        print(f"✓ Added Razorpay initialization after line {i+1}")

# Write back to file
with open(api_file, 'w') as f:
    f.writelines(new_lines)

if import_added and init_added:
    print(f"\n✅ Successfully patched {api_file}")
    print("Razorpay import and initialization added!")
else:
    print(f"\n❌ Failed to patch file")
    if not import_added:
        print("  - Could not find openpyxl import line")
    if not init_added:
        print("  - Could not find logger initialization line")
    sys.exit(1)
