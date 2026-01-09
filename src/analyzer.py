
import fitz
from collections import Counter
from typing import List, Tuple, Set

class LayoutConfig:
    def __init__(self):
        self.header_y_threshold: float = 0.0
        self.footer_y_threshold: float = 1000.0 # Initialize with a large value
        self.ignored_text: Set[str] = set()

def analyze_layout(pdf_path: str, sample_size: int = 50) -> LayoutConfig:
    """
    Analyzes the PDF to determine layout properties like header/footer regions.
    Checks top 10% and bottom 10% of pages for repeating text.
    """
    doc = fitz.open(pdf_path)
    config = LayoutConfig()
    total_pages = len(doc)
    
    if total_pages == 0:
        return config

    # Select sample pages spread across the book
    step = max(1, total_pages // sample_size)
    sample_pages = range(0, total_pages, step)
    
    header_candidates = []
    footer_candidates = []
    
    page_height = 0
    
    for page_num in sample_pages:
        page = doc[page_num]
        page_height = page.rect.height
        
        # Get all text blocks
        blocks = page.get_text("dict")["blocks"]
        
        for block in blocks:
            if block["type"] != 0: # 0 is text
                continue
                
            for line in block["lines"]:
                for span in line["spans"]:
                    text = span["text"].strip()
                    if not text:
                        continue
                        
                    # y0 is top, y1 is bottom of the span
                    y0, y1 = span["bbox"][1], span["bbox"][3]
                    
                    # Check top 15% for headers
                    if y1 < page_height * 0.15:
                        header_candidates.append((round(y1, 1), text))
                        
                    # Check bottom 15% for footers
                    if y0 > page_height * 0.85:
                        footer_candidates.append((round(y0, 1), text))

    # Analyze Candidates
    # We look for text that repeats often (e.g. > 20% of sample pages) 
    # OR Y-positions that have content in > 50% of sample pages
    
    # Strategy: Find the lowest Y that consistently contains repeated text (Header)
    # And highest Y that consistently contains repeated text (Footer)
    
    # Simple count of text occurrences
    header_text_counts = Counter([t for _, t in header_candidates])
    footer_text_counts = Counter([t for _, t in footer_candidates])
    
    threshold_count = len(sample_pages) * 0.3 # If text appears in 30% of sample, it's likely a header/footer
    
    potential_header_y = []
    for y, text in header_candidates:
        if header_text_counts[text] > threshold_count or text.isdigit(): # Page numbers often unique but commonly in header/footer
             potential_header_y.append(y)
             
    potential_footer_y = []
    for y, text in footer_candidates:
         if footer_text_counts[text] > threshold_count or text.isdigit():
             potential_footer_y.append(y)
             
    if potential_header_y:
        # For header, we want to cut off everything ABOVE the lowest frequent header line + margin
        config.header_y_threshold = max(potential_header_y) + 2
        
    if potential_footer_y:
        # For footer, we want to cut off everything BELOW the highest frequent footer line - margin
        config.footer_y_threshold = min(potential_footer_y) - 2
    else:
        config.footer_y_threshold = page_height # Reset if no footer found

    print(f"Detected Header Threshold: {config.header_y_threshold}")
    print(f"Detected Footer Threshold: {config.footer_y_threshold}")
    
    return config
