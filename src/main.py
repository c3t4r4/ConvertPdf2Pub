
import argparse
import sys
import os
from .analyzer import analyze_layout
from .extractor import extract_content
from .epub_maker import create_epub

def main():
    parser = argparse.ArgumentParser(description="Convert PDF to EPUB with smart cleaning.")
    parser.add_argument("input_pdf", help="Path to input PDF file")
    parser.add_argument("output_epub", help="Path to output EPUB file")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_pdf):
        print(f"Error: Input file '{args.input_pdf}' not found.")
        sys.exit(1)
        
    print(f"Analyzing {args.input_pdf}...")
    try:
        config = analyze_layout(args.input_pdf)
    except Exception as e:
        print(f"Error analyzing layout: {e}")
        sys.exit(1)
    
    print("Extracting content...")
    try:
        content = extract_content(args.input_pdf, config)
    except Exception as e:
        print(f"Error extracting content: {e}")
        sys.exit(1)
        
    if not content:
        print("Warning: No content extracted. Check if the PDF is image-based (OCR needed) or if thresholds are too aggressive.")
    
    print(f"Creating EPUB: {args.output_epub}...")
    try:
        create_epub(content, args.output_epub)
    except Exception as e:
        print(f"Error creating EPUB: {e}")
        sys.exit(1)
    
    print("Done!")

if __name__ == "__main__":
    main()
