
import requests
import re
import os
from typing import Dict, List, Optional

def clean_filename(filename: str) -> str:
    """
    Cleans the filename to be used as a search query.
    Removes extensions, underscores, and special chars.
    """
    name = os.path.splitext(os.path.basename(filename))[0]
    # Replace underscores and hyphens with spaces
    name = name.replace('_', ' ').replace('-', ' ')
    # Remove citations or weird brackets like [PDF]
    name = re.sub(r'\[.*?\]', '', name)
    name = re.sub(r'\(.*?\)', '', name)
    # Remove extra spaces
    return " ".join(name.split())

def fetch_metadata(filename: str) -> Dict:
    """
    Fetches metadata from Google Books API based on filename.
    Returns a dict with 'title', 'authors', 'language'.
    """
    base_name = os.path.splitext(os.path.basename(filename))[0]
    
    # Try to parse "Title - Author" pattern
    # Handling specific " - " separator
    parts = base_name.split(' - ')
    
    title_query = base_name
    author_query = ""
    
    if len(parts) >= 2:
        title_query = parts[0]
        # The rest is likely author info
        potential_author = " ".join(parts[1:])
        # Clean weird artifacts like "Autor (Name)" -> "Name" if possible
        # Or just use it as is if it looks like a name
        # Remove "Autor" if it appears as a prefix words
        potential_author = re.sub(r'(?i)^\s*autor\s*', '', potential_author)
        # Remove parentheses keeping content? Or removing content? 
        # User has "(Andrew Hunt...)", we want "Andrew Hunt..."
        # So we should NOT remove parentheses content blindly if it's the author part.
        
        # Heuristic: if parens extract is long enough, use it as author
        match = re.search(r'\((.*?)\)', potential_author)
        if match:
             author_query = match.group(1)
        else:
             author_query = potential_author
             
        print(f"Parsed Filename: Title='{title_query}', Author='{author_query}'")
    else:
        # Standard cleaning for single string
        title_query = clean_filename(filename)

    defaults = {
        "title": title_query,
        "authors": [author_query] if author_query else ["Unknown"],
        "language": "pt-BR"
    }
    
    print(f"Searching metadata for Title: '{title_query}' Author: '{author_query}'...")
    
    try:
        url = "https://www.googleapis.com/books/v1/volumes"
        
        # Construct advanced query
        q = f'intitle:"{title_query}"'
        if author_query:
            q += f' inauthor:"{author_query}"'
            
        params = {
            "q": q,
            "maxResults": 1,
            "printType": "books"
        }
        
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        
        data = response.json()
        
        if "items" in data and len(data["items"]) > 0:
            info = data["items"][0]["volumeInfo"]
            
            title = info.get("title", defaults["title"])
            authors = info.get("authors", defaults["authors"])
            language = info.get("language", defaults["language"])
            
            # Extended Metadata
            published_date = info.get("publishedDate", "")
            publisher = info.get("publisher", "")
            
            # Description Parsing & Formatting
            import html
            raw_desc = info.get("description", "")
            # Unescape HTML entities
            clean_desc = html.unescape(raw_desc)
            # Replace tags with newlines
            clean_desc = clean_desc.replace("<br>", "\n").replace("<p>", "\n\n").replace("</p>", "").replace(".", ".\n").replace(" ;", ";").replace("; ", ";\n")
            # Remove remaining tags
            clean_desc = re.sub(r'<[^>]+>', '', clean_desc)
            # Normalize whitespace but preserve newlines
            # Split by newlines, strip each line, then rejoin with double newlines if it looks like paragraphs
            # Or just ensure distinct blocks
            lines = [line.strip() for line in clean_desc.splitlines() if line.strip()]
            clean_desc = "\n\n".join(lines)
            
            categories = info.get("categories", [])
            identifiers = info.get("industryIdentifiers", [])
            
            # Ratings
            rating = info.get("averageRating") # Float 1-5
            # ratings_count = info.get("ratingsCount") # Not used for calibre tag but good to know
            
            google_id = data["items"][0].get("id")
            
            description = clean_desc
            
            isbn = ""
            # Prefer ISBN_13, then ISBN_10
            for ident in identifiers:
                if ident["type"] == "ISBN_13":
                    isbn = ident["identifier"]
                    break
                if ident["type"] == "ISBN_10" and not isbn:
                    isbn = ident["identifier"]

            # Try to get cover image
            image_links = info.get("imageLinks", {})
            cover_url = ""
            
            # Strategy:
            # 1. Look for explicit large sizes
            for size in ["extraLarge", "large", "medium"]:
                if size in image_links:
                    cover_url = image_links[size]
                    break
            
            # 2. If only small/thumbnail, try URL hack to upgrade quality
            if not cover_url and "thumbnail" in image_links:
                # Example: http://books.google.com/books/content?id=...&printsec=frontcover&img=1&zoom=1&edge=curl&source=gbs_api
                # Hack: change zoom=1 to zoom=3 (or remove), remove edge=curl
                base_thumb = image_links["thumbnail"]
                # Replace zoom=1 with zoom=3 (approx 1280px width usually allowed)
                # Also remove edge=curl which adds the page curl effect
                if "zoom=1" in base_thumb:
                     cover_url = base_thumb.replace("zoom=1", "zoom=3")
                else:
                     cover_url = base_thumb + "&zoom=3"
                
                cover_url = cover_url.replace("&edge=curl", "")
            
            cover_data = None
            if cover_url:
                try:
                    # Google books often returns http, force https usually better but check
                    cover_url = cover_url.replace("http://", "https://")
                    print(f"Downloading cover from: {cover_url}...")
                    img_resp = requests.get(cover_url, timeout=10)
                    img_resp.raise_for_status()
                    cover_data = img_resp.content
                    print("Cover image downloaded successfully.")
                except Exception as img_err:
                    print(f"Failed to download cover: {img_err}")
                    # Fallback to simple thumbnail if hacked URL fails
                    if "thumbnail" in image_links and cover_url != image_links["thumbnail"]:
                        try:
                            print("Retrying with standard thumbnail...")
                            cover_url = image_links["thumbnail"].replace("http://", "https://")
                            img_resp = requests.get(cover_url, timeout=10)
                            img_resp.raise_for_status()
                            cover_data = img_resp.content
                        except:
                            pass

            print(f"Found match: {title} by {', '.join(authors)}")
            return {
                "title": title,
                "authors": authors,
                "language": language,
                "cover_data": cover_data,
                "published_date": published_date,
                "publisher": publisher,
                "description": description,
                "subjects": categories,
                "isbn": isbn,
                "rating": rating,
                "google_id": google_id
            }
        else:
            print("No metadata found online. Using filename info.")
            return defaults
            
    except Exception as e:
        print(f"Metadata search failed: {e}")
        return defaults
