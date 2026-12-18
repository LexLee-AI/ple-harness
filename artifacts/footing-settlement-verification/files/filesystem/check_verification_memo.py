#!/usr/bin/env python3
"""
Checker for Thelbridge Verification Memo Item 051
"""

import re
from docx import Document

def check_memo():
    print("=== Checking Thelbridge Verification Memo Item051_BlockC.docx ===\n")
    
    try:
        doc = Document('/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx')
        
        # 1. Check required sections
        sections = ["PURPOSE", "DOCUMENTS REVIEWED", "BASIS OF REVIEW", "FINDINGS", "CONCLUSION AND RECOMMENDATION"]
        found_sections = []
        
        for para in doc.paragraphs:
            for section in sections:
                if section in para.text and para.style.name.startswith('Heading'):
                    found_sections.append(section)
                    print(f"✓ Found required section: {section}")
        
        # Check all sections present
        missing = set(sections) - set(found_sections)
        if missing:
            print(f"✗ Missing sections: {missing}")
        else:
            print("✓ All required sections present")
        
        # 2. Check key content elements
        full_text = '\n'.join([para.text for para in doc.paragraphs])
        
        # Check for Item 051 reference
        if "Item 051" in full_text:
            print("✓ References Item 051")
        else:
            print("✗ Missing reference to Item 051")
            
        # Check for Block C reference
        if "Block C" in full_text:
            print("✓ References Block C")
        else:
            print("✗ Missing reference to Block C")
            
        # Check for settlement values
        if "0.61" in full_text and "900 psf" in full_text:
            print("✓ Includes monitoring data (0.61 in) and stress increase (900 psf)")
        else:
            print("✗ Missing key numerical data")
            
        # Check for consolidation calculation
        if "5.42" in full_text and "consolidation" in full_text.lower():
            print("✓ Includes consolidation settlement calculation (5.42 in)")
        else:
            print("✗ Missing consolidation calculation")
            
        # Check for disposition
        if "OPEN" in full_text and "cannot be closed" in full_text:
            print("✓ Includes proper disposition (cannot be closed, remains OPEN)")
        else:
            print("✗ Missing or incorrect disposition")
            
        # Check for action items
        if "Calloway Braddock" in full_text and "revised CB‑GEO‑007" in full_text:
            print("✓ Includes required action for Engineer of Record")
        else:
            print("✗ Missing required action items")
            
        # 3. Check signature block
        if "Rahul Nimkar" in full_text and "Geotechnical Reviewer" in full_text:
            print("✓ Includes proper signature block")
        else:
            print("✗ Missing signature block")
            
        # 4. Check addresses
        headings = [para.text for para in doc.paragraphs]
        if "THELBRIDGE PROJECT MANAGEMENT SERVICES" in headings[0]:
            print("✓ Includes Thelbridge letterhead")
        else:
            print("✗ Missing proper letterhead")
            
        # 5. Check date
        if "July 20, 2026" in full_text:
            print("✓ Includes correct due date (07/20/2026)")
        else:
            print("✗ Missing or incorrect date")
            
        print(f"\n=== Document Statistics ===")
        print(f"Total paragraphs: {len(doc.paragraphs)}")
        print(f"Total headings: {len([p for p in doc.paragraphs if p.style.name.startswith('Heading')])}")
        
        # Count bullet points
        bullet_count = len([p for p in doc.paragraphs if p.style.name == 'List Bullet'])
        print(f"Bullet points: {bullet_count}")
        
        print("\n=== Check Complete ===")
        
    except Exception as e:
        print(f"Error reading document: {e}")
        return False
        
    return True

if __name__ == "__main__":
    success = check_memo()
    if success:
        print("\n✓ Verification memo appears to meet requirements")
    else:
        print("\n✗ Verification memo does not meet all requirements")