
from ebooklib import epub
import os
from typing import List, Dict

def create_epub(content: List[Dict], images: Dict[str, bytes], output_path: str, metadata: Dict):
    """
    Generates an EPUB file from the extracted content.
    content: List of {'title': str, 'content': str}
    images: Dict of filename -> bytes
    metadata: Dict with title, authors, language
    """
    book = epub.EpubBook()
    
    # Set basic metadata
    book.set_identifier(os.path.basename(output_path))
    book.set_title(metadata.get("title", "Untitled"))
    book.set_language(metadata.get("language", "pt-BR"))
    
    # Add Authors
    authors = metadata.get("authors", [])
    if not authors:
         authors = ["Unknown Author"]
    for i, author in enumerate(authors):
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
         
    if metadata.get("isbn"):
        # Overwrite default ID if we have a real ISBN
        book.set_identifier(metadata["isbn"])
        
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
        
        book.add_item(c)
        epub_chapters.append(c)
        toc.append(c)
        
    # Define Table of Contents
    book.toc = tuple(toc)
    
    # Add default NCX and Nav file
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    
    # Define CSS style
    # Justified text, indentation for paragraphs, readable line height
    style = '''
    body { 
        font-family: serif; 
        line-height: 1.5;
        margin: 5%;
        hyphens: auto; 
    } 
    p { 
        margin-top: 0;
        margin-bottom: 0;
        text-indent: 1.5em; 
        text-align: justify;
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
        font-family: monospace;
        background-color: #f5f5f5;
        padding: 0.5em;
        margin: 1em 0;
        text-align: left;
        text-indent: 0;
        border-radius: 4px;
        font-size: 0.9em;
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
    
    # Add spine
    book.spine = ['nav'] + epub_chapters
    
    epub.write_epub(output_path, book, {})
