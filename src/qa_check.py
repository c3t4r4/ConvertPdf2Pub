
from ebooklib import epub
import re
import os
import sys
import subprocess
import shutil

def run_epubcheck(epub_path: str) -> list:
    """
    Runs epubcheck if available. returns list of warnings/errors.
    """
    if not shutil.which("epubcheck"):
        return ["Info: 'epubcheck' not found in PATH. Skipping strict validation."]
    
    print("Running epubcheck (external tool)...")
    try:
        # Run epubcheck and capture output
        result = subprocess.run(
            ["epubcheck", epub_path], 
            capture_output=True, 
            text=True
        )
        
        output_lines = []
        if result.returncode == 0:
             output_lines.append("epubcheck passed successfully.")
        else:
             # Filter interesting lines
             for line in result.stderr.split('\n'):
                 if "ERROR" in line or "WARNING" in line:
                     output_lines.append(f"[epubcheck] {line.strip()}")
                 elif "Validating" in line or "No errors" in line:
                     output_lines.append(f"[epubcheck] {line.strip()}")
                     
        return output_lines
    except Exception as e:
        return [f"Error running epubcheck: {e}"]

def check_epub(epub_path: str) -> dict:
    """
    Checks the EPUB for common issues.
    Returns a dictionary of issues found.
    """
    print(f"Running QA check on {os.path.basename(epub_path)}...")
    
    issues = {
        "orphaned_headers": [],
        "orphaned_page_numbers": [],
        "broken_images": [],
        "image_count": 0,
        "warnings": [],
        "epubcheck_output": []
    }
    
    # Run internal checks
    try:
        book = epub.read_epub(epub_path)
    except Exception as e:
        issues["warnings"].append(f"Failed to read EPUB: {e}")
        return issues
        
    # Check items
    for item in book.get_items():
        if item.get_type() == epub.EpubHtml:
            content = item.get_content().decode('utf-8')
            
            # Check for Header Artifacts (e.g., "Chapter" in middle of text not a tag)
            # This is hard to do perfectly, but we look for suspicious patterns
            # e.g. a line that is just "Chapter \d" or "Page \d"
            
            # Simple heuristic regexes
            
            # "Page X" appearing in the middle of a paragraph
            # We strip html tags first for text analysis?
            text_only = re.sub('<[^<]+?>', '', content)
            
            # Find "Page \d+" standing alone or in weird places
            # This regex looks for "Page N" surrounded by spaces/newlines
            page_matches = re.finditer(r'(?i)\bPage\s+\d+\b', text_only)
            for m in page_matches:
                # If it's at start of line, might be a missed footer/header
                issues["orphaned_page_numbers"].append(f"Found '{m.group(0)}' in {item.file_name}")

            # Check for header-like text
            # "Chapter N"
            # If it's inside an <h1> it's fine. If it's in a <p>, might be wrong.
            # We look at the raw html for this.
            
            p_matches = re.finditer(r'<p>(.*?)</p>', content, re.DOTALL)
            for pm in p_matches:
                p_text = pm.group(1)
                if re.match(r'(?i)^\s*chapter\s+\d+\s*$', p_text):
                    issues["orphaned_headers"].append(f"Potential orphaned chapter heading in <p>: '{p_text}' in {item.file_name}")

        elif item.get_type() == epub.EpubImage:
            issues["image_count"] += 1
            if len(item.content) < 100: # Arbitrary small size
                issues["broken_images"].append(f"Image {item.file_name} is too small ({len(item.content)} bytes)")
    
    # Run external epubcheck
    issues["epubcheck_output"] = run_epubcheck(epub_path)
    
    return issues

def print_report(issues: dict):
    print("\n[QA REPORT]")
    print(f"Images found: {issues['image_count']}")
    
    if issues["orphaned_page_numbers"]:
        print("\n[!] Potential Orphaned Page Numbers:")
        for msg in issues["orphaned_page_numbers"][:10]: # Limit output
            print(f"  - {msg}")
        if len(issues["orphaned_page_numbers"]) > 10:
            print(f"  ... and {len(issues['orphaned_page_numbers']) - 10} more.")
            
    if issues["orphaned_headers"]:
        print("\n[!] Potential Orphaned Headers:")
        for msg in issues["orphaned_headers"][:10]:
             print(f"  - {msg}")
             
    if issues["broken_images"]:
        print("\n[!] Broken/Small Images:")
        for msg in issues["broken_images"]:
            print(f"  - {msg}")
            
    if not (issues["orphaned_page_numbers"] or issues["orphaned_headers"] or issues["broken_images"] or issues["warnings"]):
        print("\n[OK] No obvious issues found.")
    
    if issues["warnings"]:
        print("\n[!] System Warnings:")
        for w in issues["warnings"]:
            print(f"  - {w}")

    if issues.get("epubcheck_output"):
        print("\n[External epubcheck Report]")
        for line in issues["epubcheck_output"]:
            print(f"  {line}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        repo = check_epub(sys.argv[1])
        print_report(repo)
    else:
        print("Usage: python qa_check.py <path_to_epub>")
