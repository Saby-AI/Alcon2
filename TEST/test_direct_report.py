import json
from pathlib import Path
from report_generator import EnhancedReportGenerator

# Load the JSON data directly
with open('OUTPUT/optimization_report_regulatory_standard_1765710038.json', 'r') as f:
    data = json.load(f)

# Get changes data
changes_data = data['changes']
print(f"Changes keys: {list(changes_data.keys())}")
print(f"Counts: {[(k, len(v) if isinstance(v, list) else 'not_list') for k, v in changes_data.items()]}")

# Convert to the format expected by report generator
changes_list = []

# Add unchanged elements
for item in changes_data.get('unchanged', []):
    item_copy = item.copy()
    item_copy['change_type'] = 'unchanged'
    changes_list.append(item_copy)

# Add added elements  
for item in changes_data.get('added', []):
    item_copy = item.copy()
    item_copy['change_type'] = 'added'
    changes_list.append(item_copy)

# Add removed elements
for item in changes_data.get('removed', []):
    item_copy = item.copy()
    item_copy['change_type'] = 'removed'
    changes_list.append(item_copy)
    
# Add modified elements (these have old_element/new_element structure)
for item in changes_data.get('modified', []):
    if 'old_element' in item and 'new_element' in item:
        # Add the old element as removal
        old_copy = item['old_element'].copy()
        old_copy['change_type'] = 'removed'
        changes_list.append(old_copy)
        
        # Add the new element as addition
        new_copy = item['new_element'].copy()
        new_copy['change_type'] = 'added'
        changes_list.append(new_copy)

print(f"Final changes_list: {len(changes_list)} items")
if len(changes_list) > 0:
    print(f"First item type: {changes_list[0].get('change_type')}")
    print(f"First item keys: {list(changes_list[0].keys())}")
    if 'content' in changes_list[0]:
        print(f"Content preview: {changes_list[0]['content'][:100]}...")

# Test report generation directly
metadata = {
    'old_file': 'Regulatory Document 2021 CH-174-PHA- 1.pdf',
    'new_file': 'Regulatory Document 2024 CH-174-PHA- 1.pdf',
    'config_type': 'regulatory_standard',
    'session_id': 'test_direct',
    'old_document': 'Regulatory Document 2021 CH-174-PHA- 1.pdf',
    'new_document': 'Regulatory Document 2024 CH-174-PHA- 1.pdf'
}
summary = data.get('statistics', {})

print("Creating report generator...")
try:
    report_generator = EnhancedReportGenerator(changes_list, metadata, summary)
    print("Report generator created successfully")
    
    output_dir = Path("OUTPUT")
    html_path = report_generator.generate_enhanced_html_report(output_dir)
    print(f"Report generated: {html_path}")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()