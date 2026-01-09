
import fitz
import re
from typing import List, Dict, Optional, Tuple
from .analyzer import LayoutConfig

def extract_content(pdf_path: str, config: LayoutConfig) -> Tuple[List[Dict], Dict[str, bytes]]:
    """
    Extracts text and image content from PDF.
    Returns:
        chapters: List of {'title': str, 'content': str (html)}
        images: Dict mapping image_filename -> image_bytes
    """
    doc = fitz.open(pdf_path)
    
    raw_elements = []  # List of {'type': 'text'|'image', ...}
    images = {}
    image_counter = 0

    # 1. Extract Elements (Text Lines and Images)
    all_x0 = []
    
    for page in doc:
        # Text
        text_blocks = page.get_text("dict")["blocks"]
        for block in text_blocks:
            if block["type"] == 0: # Text
                for line in block["lines"]:
                    if not line["spans"]: continue
                    x0, y0, x1, y1 = line["bbox"]
                    
                    if y1 < config.header_y_threshold: continue
                    if y0 > config.footer_y_threshold: continue
                    
                    line_text = ""
                    font_size = 0
                    font_name = ""
                    for span in line["spans"]:
                        line_text += span["text"]
                        font_size = max(font_size, span["size"])
                        if not font_name: font_name = span["font"] # Take first font
                    
                    if line_text.strip():
                        # Filter out basic noise but be careful with code
                        clean_text = line_text.strip()
                        if clean_text in ["•", "·", "..", "..."]: 
                             continue
                        
                        raw_elements.append({
                            "type": "text",
                            "text": line_text,
                            "size": font_size,
                            "font": font_name,
                            "y0": y0,
                            "y1": y1,
                            "x0": x0
                        })
                        all_x0.append(x0)
            
            elif block["type"] == 1: # Image
                x0, y0, x1, y1 = block["bbox"]
                if y1 < config.header_y_threshold: continue
                if y0 > config.footer_y_threshold: continue
                
                # Extract image
                image_bytes = block["image"]
                ext = block["ext"]
                image_filename = f"image_{image_counter}.{ext}"
                images[image_filename] = image_bytes
                
                raw_elements.append({
                    "type": "image",
                    "filename": image_filename,
                    "y0": y0,
                    "y1": y1,
                    "x0": x0,
                    "size": 0 
                })
                image_counter += 1

    # Calculate median left margin to detect indentation
    if all_x0:
        all_x0.sort()
        median_x0 = all_x0[len(all_x0)//2]
    else:
        median_x0 = 0

    # 2. Reconstruct Structure with Smart Paragraph Detection
    chapters = []
    current_chapter_title = "Unknown Chapter"
    current_chapter_body = [] # List of strings (html paragraphs)
    
    # 2. Reconstruct Structure with Code & Paragraph Detection
    chapters = []
    current_chapter_title = "Unknown Chapter"
    current_chapter_body = [] 
    
    import html
    
    # State buffers
    current_para = [] # List of text lines
    current_code_block = [] # List of code lines (raw)
    
    prev_y1 = -1
    prev_x0 = -1
    
    def flush_para():
        if current_para:
            p_text = " ".join(current_para).strip()
            # De-hyphenation: remove hyphen at end of word if next word follows immediately
            # Simple heuristic: "word- " -> "word"
            p_text = p_text.replace("- ", "") 
            if p_text:
                safe_text = html.escape(p_text)
                current_chapter_body.append(f"<p>{safe_text}</p>")
            current_para.clear()

    def flush_code():
        if current_code_block:
            # Join with newlines, escape html
            code_text = "\n".join(current_code_block)
            safe_code = html.escape(code_text)
            current_chapter_body.append(f"<pre>{safe_code}</pre>")
            current_code_block.clear()

    def is_monospaced(font_name: str) -> bool:
        lower = font_name.lower()
        return any(x in lower for x in ["mono", "cour", "consol", "typewriter", "fixed"])

    def is_toc_line(text: str) -> bool:
        # Heuristic: ends with a number, contains typical TOC leaders like "..." or ". . ."
        # and usually has a title before it.
        # Example: "Chapter 1 . . . . . . . 24"
        clean = text.strip()
        if not clean: return False
        
        # Must end with number
        if not re.search(r'\d+$', clean):
             return False
             
        # Must contain sequence of dots
        if "..." in clean or ". ." in clean or "…" in clean:
             return True
             
        # Also check for simple "Chapter X    Page Y" pattern (large gap)
        # This is harder without reliable spacing info in text string, but dots are common.
        return False

    def flush_toc(toc_text: str):
         # Clean up the leaders to avoid visual mess if needed, or keep them if they look ok.
         # For epub, usually better to replace many spaces/dots with a single leader style or just "..."
         # But let's keep it simple for now, just wrap it safe.
         safe_text = html.escape(toc_text)
         current_chapter_body.append(f'<p class="toc-entry">{safe_text}</p>')

    for elem in raw_elements:
        if elem["type"] == "text":
            text = elem["text"].strip() 
            raw_text = elem["text"].rstrip() 
            
            # Check for Header
            is_header = False
            if not is_monospaced(elem["font"]) and (elem["size"] > 14 or re.match(r"(?i)^chapter\s+\d+", text)):
                 is_header = True
            
            if is_header:
                flush_para()
                flush_code()
                if current_chapter_body:
                    chapters.append({
                        "title": current_chapter_title,
                        "content": "\n".join(current_chapter_body)
                    })
                current_chapter_title = text
                current_chapter_body = []
                prev_y1 = elem["y1"]
                continue

            # Check for Code Block
            if is_monospaced(elem["font"]):
                flush_para()
                current_code_block.append(raw_text)
                prev_y1 = elem["y1"]
                continue
            else:
                flush_code()
            
            # Check for TOC Line
            if is_toc_line(text):
                flush_para() # Ensure prev paragraph is closed
                flush_toc(text)
                prev_y1 = elem["y1"]
                continue

            # Normal Text Paragraph Logic
            is_new_para = False
            
            # 1. Indentation
            if elem["x0"] > median_x0 + elem["size"] * 0.5:
                is_new_para = True
            
            # 2. Vertical Spacing
            if prev_y1 != -1 and (elem["y0"] - prev_y1) > elem["size"] * 0.6:
                 is_new_para = True
                 
            # 3. Continuity Override (The "Smart" Link)
            if current_para:
                last_line = current_para[-1].strip()
                if last_line and not last_line[-1] in ".?!:":
                    # Smart merge
                    if text and not text[0].isupper():
                        is_new_para = False
                        
            # TOC Protection Override:
            # If previous line was TOC, always start new paragraph (don't merge into TOC)
            # This is handled by flushing TOC immediately above.
            # But what if THIS line is normal text but looks like continuation of previous normal text?
            # Standard logic applies.
            
            if is_new_para and current_para:
                flush_para()
            
            current_para.append(text)
            prev_y1 = elem["y1"]
            prev_x0 = elem["x0"]
                
        elif elem["type"] == "image":
            flush_para()
            flush_code()
            img_tag = f'<img src="{elem["filename"]}" alt="Image" />'
            current_chapter_body.append(img_tag)
            prev_y1 = elem["y1"]

    flush_para()
    flush_code()
    
    # Add last chapter
    if current_chapter_body or current_chapter_title:
         chapters.append({
            "title": current_chapter_title,
            "content": "\n".join(current_chapter_body)
        })
         
    return chapters, images
