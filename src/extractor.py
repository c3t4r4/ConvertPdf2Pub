
import fitz
import re
from typing import List, Dict, Optional
from .analyzer import LayoutConfig

def extract_content(pdf_path: str, config: LayoutConfig) -> List[Dict]:
    """
    Extracts text content from PDF, applying cleaning rules based on LayoutConfig.
    Returns a list of chapters, where each chapter is {'title': str, 'content': str (html)}.
    """
    doc = fitz.open(pdf_path)
    
    raw_lines = []
    
    # 1. Extract Valid Lines
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        for block in blocks:
            if block["type"] != 0: 
                continue
            
            for line in block["lines"]:
                # Check bounds against config
                # We use the bbox of the line or the first span
                if not line["spans"]: continue
                
                y0, y1 = line["bbox"][1], line["bbox"][3]
                
                # Filter out header/footer
                if y1 < config.header_y_threshold:
                    continue
                if y0 > config.footer_y_threshold:
                    continue
                    
                line_text = ""
                font_size = 0
                for span in line["spans"]:
                    line_text += span["text"]
                    font_size = max(font_size, span["size"]) # simplify: max font of line
                
                if line_text.strip():
                    raw_lines.append({
                        "text": line_text,
                        "size": font_size,
                        "y": y0
                    })

    # 2. Reconstruct Paragraphs and De-hyphenate
    processed_paragraphs = []
    current_para = []
    
    for i, line in enumerate(raw_lines):
        text = line["text"].strip()
        
        if not current_para:
            current_para.append(text)
            continue
            
        previous_text = current_para[-1]
        
        # De-hyphenation check
        if previous_text.endswith("-"):
            # Ensure it's a real hyphenation (next line starts with lowercase usually)
            # But converting pdf to epub, better to join.
            current_para[-1] = previous_text[:-1] + text
        else:
            # Heuristic for new paragraph:
            # If the current line is possibly a header (large font) or far away, start new.
            # For now, simple logic: just join with space. 
            # Ideally we check indents or vertical spacing, but that's hard with just lines.
            
            # Let's assume distinct blocks in PDF usually mean distinct paragraphs if spacing is large.
            # But line-by-line, we might just be merging lines of one paragraph.
            
            # Simple heuristic: If line ends with sentence punctuation, mapped to a break? 
            # No, that's dangerous.
            
            # Let's use a simpler approach used in many converters:
            # If the line is short compared to page width, it might be end of paragraph.
            # But we don't have page width easily here without keeping context.
            
            # Fallback: Just append with space. We rely on the PDF blocks structure usually, 
            # but we flattened it.
            
            # Wait, using raw blocks is safer for paragraph detection.
            # Let's pivot: Keep block structure for paragraph boundaries.
            pass
    
    # REDO: Process Block by Block to keep paragraph integrity
    
    chapters = []
    current_chapter_title = "Unknown Chapter"
    current_chapter_body = []
    
    doc = fitz.open(pdf_path) # Re-open or just use existing
    
    for page in doc:
        blocks = page.get_text("dict")["blocks"]
        
        # Sort blocks vertically? Usually they come sorted.
        
        for block in blocks:
            if block["type"] != 0: continue
            
            bbox = block["bbox"]
            y0, y1 = bbox[1], bbox[3]
            
            # Filter Header/Footer (Entire Block)
            # If center of block is in forbidden zone? Or strictly entirely inside?
            # Safer: If 80% of block is in forbidden zone.
            # Or just check top/bottom.
            
            if y1 < config.header_y_threshold: continue
            if y0 > config.footer_y_threshold: continue
            
            block_text = ""
            block_font_size = 0
            
            # Process lines in block
            lines_text = []
            for line in block["lines"]:
                l_text = "".join(s["text"] for s in line["spans"])
                block_font_size = max(block_font_size, max([s["size"] for s in line["spans"]] or [0]))
                lines_text.append(l_text)
            
            # De-hyphenate within block
            # Actually hyphenation often happens ACROSS blocks (page break).
            # This is tricky.
            
            # Simply join lines with space for now.
            full_block_text = " ".join(lines_text).strip()
            
            if not full_block_text: continue

            # Chapter Detection (Heuristic: Large Font + "Chapter" or just very large)
            # Threshold: > 1.5x average font? 
            # For now, let's hardcode a size check or text check.
            is_header = False
            if block_font_size > 15 or re.match(r"(?i)^chapter\s+\d+", full_block_text): 
                # Found a potential chapter
                if current_chapter_body:
                    chapters.append({
                        "title": current_chapter_title,
                        "content": "\n\n".join(current_chapter_body)
                    })
                current_chapter_title = full_block_text
                current_chapter_body = []
                is_header = True
            
            if not is_header:
                current_chapter_body.append(full_block_text)
    
    # Add last chapter
    if current_chapter_body or current_chapter_title:
         chapters.append({
            "title": current_chapter_title,
            "content": "\n\n".join(current_chapter_body)
        })
         
    return chapters
