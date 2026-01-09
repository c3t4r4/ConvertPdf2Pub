
from ebooklib import epub
import os
from typing import List, Dict

def create_epub(content: List[Dict], output_path: str):
    """
    Generates an EPUB file from the extracted content.
    content: List of {'title': str, 'content': str}
    """
    book = epub.EpubBook()
    
    # Set basic metadata
    book.set_identifier(os.path.basename(output_path))
    book.set_title(os.path.splitext(os.path.basename(output_path))[0])
    book.set_language('en')
    book.add_author('Unknown Author') # Hardcoded for now, could be inferred
    
    # Create chapters
    epub_chapters = []
    toc = []
    
    for i, chapter_data in enumerate(content):
        chapter_title = chapter_data["title"]
        chapter_body = chapter_data["content"]
        
        # Create HTML content
        # Simple formatting: minimal CSS
        html_content = f"<h1>{chapter_title}</h1>"
        
        # Convert plain text paragraphs to <p>
        paragraphs = chapter_body.split("\n\n")
        for p in paragraphs:
            if p.strip():
                html_content += f"<p>{p.strip()}</p>"
        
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
    style = 'body { font-family: sans-serif; } p { margin-bottom: 1em; }'
    nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style)
    book.add_item(nav_css)
    
    # Add spine
    book.spine = ['nav'] + epub_chapters
    
    epub.write_epub(output_path, book, {})
