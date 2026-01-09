
from ebooklib import epub
import os
from typing import List, Dict
import zipfile
import re

def patch_opf(epub_path: str, metadata: Dict):
    """
    Manually patches the content.opf file to ensure EPUB 2.0 compatibility
    and inject correct identifiers for Calibre.
    """
    temp_epub = epub_path + ".tmp"
    
    with zipfile.ZipFile(epub_path, 'r') as zin, zipfile.ZipFile(temp_epub, 'w') as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            
            if item.filename.endswith('content.opf'):
                content = data.decode('utf-8')
                
                # 1. Keep version="3.0" (Do not downgrade, fixes structural errors)
                # content = content.replace('version="3.0"', 'version="2.0"')
                
                # 2. Inject Identifiers
                # We look for the closing metadata tag to insert before it
                meta_chunk = ""
                
                if metadata.get("isbn"):
                    meta_chunk += f'    <dc:identifier id="isbn_id" opf:scheme="ISBN">{metadata["isbn"]}</dc:identifier>\n'
                    
                if metadata.get("google_id"):
                    meta_chunk += f'    <dc:identifier id="google_id" opf:scheme="GOOGLE">{metadata["google_id"]}</dc:identifier>\n'
                
                # Insert before </metadata>
                if meta_chunk:
                    content = content.replace('</metadata>', meta_chunk + '  </metadata>')
                
                data = content.encode('utf-8')
            
            zout.writestr(item, data)
            
    os.replace(temp_epub, epub_path)

def create_epub(content: List[Dict], images: Dict[str, bytes], output_path: str, metadata: Dict):
    """
    Generates an EPUB file from the extracted content.
    content: List of {'title': str, 'content': str}
    images: Dict of filename -> bytes
    metadata: Dict with title, authors, language
    """
    book = epub.EpubBook()
    # book.EPUB_VERSION = 2.0 # Logic handled by patch_opf
    
    # Set basic metadata
    book.set_identifier(os.path.basename(output_path))
    book.set_title(metadata.get("title", "Untitled"))
    book.set_language(metadata.get("language", "pt-BR"))
    
    for i, author in enumerate(metadata.get("authors", ["Unknown"])):
        book.add_author(author, uid=f'creator{i+1}')
        
    # Extended Metadata
    if metadata.get("published_date"):
        book.add_metadata('DC', 'date', metadata["published_date"])
    if metadata.get("publisher"):
        book.add_metadata('DC', 'publisher', metadata["publisher"])
    if metadata.get("description"):
        book.add_metadata('DC', 'description', metadata["description"])
    
    for subject in metadata.get("subjects", []):
         book.add_metadata('DC', 'subject', subject)
         
    # Identifiers (ISBN/Google) handled by patch_opf post-processing
        
    # Calibre Rating (Range 1-10)
    rating_5 = metadata.get("rating")
    if rating_5:
        try:
            rating_10 = float(rating_5) * 2
            book.add_metadata(None, "meta", str(rating_10), {"name": "calibre:rating", "content": str(rating_10)})
        except:
            pass
        
    # Set Cover
    cover_data = metadata.get("cover_data")
    if cover_data:
        # Default filename for cover
        book.set_cover("cover.jpg", cover_data)
    
    # Add Images
    for filename, data in images.items():
        # Determine media type likely from extension
        ext = filename.split('.')[-1].lower()
        media_type = f"image/{ext}"
        if ext == "jpg": media_type = "image/jpeg"
        
        img = epub.EpubImage()
        img.file_name = filename
        img.media_type = media_type
        img.content = data
        book.add_item(img)
    
    # Define CSS style
    # Justified text, indentation for paragraphs, readable line height
    style = '''
    body { 
        font-family: serif; 
        line-height: 1.5;
        margin: 0;
        padding: 0 0.5em; /* Minimal padding */
        hyphens: auto; 
    } 
    p { 
        margin-top: 0;
        margin-bottom: 0;
        text-indent: 1.5em; 
        text-align: justify;
        display: block;
    } 
    p.justify {
        text-align: justify;
        display: block;
    }
    h1, h2, h3 { 
        text-align: center; 
        margin-top: 2em; 
        margin-bottom: 1em; 
        text-indent: 0;
    }
    img { 
        max-width: 100%; 
        height: auto; 
        display: block; 
        margin: 1em auto; 
    }
    pre {
        white-space: pre-wrap;
        font-family: "Courier New", monospace;
        font-weight: bold;
        padding: 0.8em;
        margin: 1em 0;
        text-align: left;
        text-indent: 0;
        border-radius: 4px;
        filter: brightness(0.90); /* 5% mais escuro que o fundo */
        border: 1px solid currentColor;
        opacity: 0.9;
    }
    .toc-entry {
        text-align: left;
        text-indent: 0;
        margin-bottom: 0.5em;
        white-space: nowrap;
        overflow: hidden;
        text_overflow: ellipsis;
    }
    '''
    nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style)
    book.add_item(nav_css)

    # Create chapters
    epub_chapters = []
    toc = []
    
    for i, chapter_data in enumerate(content):
        chapter_title = chapter_data["title"]
        chapter_body = chapter_data["content"]
        
        # Create HTML content
        html_content = f"<h1>{chapter_title}</h1>"
        
        # Body is already HTML formatted (paragraphs and img tags)
        html_content += chapter_body
        
        c = epub.EpubHtml(title=chapter_title, file_name=f'chap_{i+1}.xhtml', lang='en')
        c.content = html_content
        
        # Link CSS
        c.add_item(nav_css)
        
        book.add_item(c)
        epub_chapters.append(c)
        toc.append(c)
    
    # Define Table of Contents
    book.toc = tuple(toc)
    
    # Add default NCX and Nav file
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    # Add spine
    book.spine = ['nav'] + epub_chapters
    
    epub.write_epub(output_path, book, {})
    
    # Post-process to fix OPF metadata for Calibre
    patch_opf(output_path, metadata)
