
import argparse
import sys
import os
from .analyzer import analyze_layout
from .extractor import extract_content
from .epub_maker import create_epub
from .metadata import fetch_metadata

def convert_one(input_pdf: str, output_epub: str) -> bool:
    print(f"Analyzing {input_pdf}...")
    try:
        config = analyze_layout(input_pdf)
    except Exception as e:
        print(f"Error analyzing layout: {e}")
        return False
    
    print("Extracting content...")
    try:
        content, images = extract_content(input_pdf, config)
    except Exception as e:
        print(f"Error extracting content: {e}")
        return False
        
    if not content:
        print("Warning: No content extracted.")
    
    print("Fetching metadata...")
    metadata = fetch_metadata(input_pdf)

    print("\n\n")
    print("Metadata:")
    for k, v in metadata.items():
        print(f"  {k}: {bool(v) if k == 'cover_data' else v}")
    print("\n\n")

    print(f"Creating EPUB: {output_epub}...")
    try:
        create_epub(content, images, output_epub, metadata)
        print(f"Successfully created {output_epub}")
        return True
    except Exception as e:
        print(f"Error creating EPUB: {e}")
        return False

def list_pdfs(pdf_dir: str):
    return sorted([f for f in os.listdir(pdf_dir) if f.casefold().endswith('.pdf')])

from .qa_check import check_epub, print_report

def interactive_mode():
    pdf_dir = "pdf"
    epub_dir = "epub"
    
    # Ensure directories exist
    if not os.path.exists(pdf_dir):
        os.makedirs(pdf_dir)
        print(f"Created input directory: {pdf_dir}/")
        print(f"Please place your PDF files in {pdf_dir}/ and run the app again.")
        return

    if not os.path.exists(epub_dir):
        os.makedirs(epub_dir)

    try:
        while True:
            print("\n" + "="*30)
            print("      PDF to EPUB Converter")
            print("="*30)
            
            files = list_pdfs(pdf_dir)
            
            if not files:
                print(f"No PDF files found in {pdf_dir}/")
                break

            print("\nAvailable Books:")
            for i, f in enumerate(files):
                # Check if converted exists
                name_without_ext = os.path.splitext(f)[0]
                out_path = os.path.join(epub_dir, f"{name_without_ext}.epub")
                status = "[Exists]" if os.path.exists(out_path) else ""
                print(f"{i + 1}. {f} {status}")
                
            print("0. Exit")
            
            choice = input("\nSelect a book to convert (enter number): ").strip()
            
            if choice == "0":
                print("Goodbye!")
                break
                
            try:
                idx = int(choice) - 1
                if 0 <= idx < len(files):
                    filename = files[idx]
                    input_path = os.path.join(pdf_dir, filename)
                    name_without_ext = os.path.splitext(filename)[0]
                    output_path = os.path.join(epub_dir, f"{name_without_ext}.epub")
                    
                    should_convert = True
                    if os.path.exists(output_path):
                        while True:
                            overwrite = input(f"File '{name_without_ext}.epub' already exists. Re-generate? (y/n) or Check Quality (c): ").lower().strip()
                            if overwrite == 'y':
                                should_convert = True
                                break
                            elif overwrite == 'n':
                                should_convert = False
                                break
                            elif overwrite == 'c':
                                should_convert = False
                                report = check_epub(output_path)
                                print_report(report)
                                input("\nPress Enter to continue...")
                                break
                    
                    if should_convert:
                        print(f"\nProcessing: {filename}")
                        success = convert_one(input_path, output_path)
                        if success:
                            print("Conversion successful! Running QA check...")
                            report = check_epub(output_path)
                            print_report(report)
                            input("\nPress Enter to continue...")
                        else:
                            input("\nConversion failed. Press Enter to continue...")
                    
                else:
                    print("Invalid selection.")
            except ValueError:
                print("Please enter a number.")
    except KeyboardInterrupt:
        print("\nGoodbye! (Interrupted)")
        return

def main():
    parser = argparse.ArgumentParser(description="Convert PDF to EPUB with smart cleaning.")
    parser.add_argument("input_pdf", nargs="?", help="Path to input PDF file")
    parser.add_argument("output_epub", nargs="?", help="Path to output EPUB file")
    
    args = parser.parse_args()
    
    if args.input_pdf and args.output_epub:
        # Single file mode (legacy/CLI support)
        if not os.path.exists(args.input_pdf):
            print(f"Error: Input file '{args.input_pdf}' not found.")
            sys.exit(1)
        convert_one(args.input_pdf, args.output_epub)
    elif args.input_pdf and not args.output_epub:
        print("Error: Output file path required when providing input file.")
    else:
        # Interactive Mode
        interactive_mode()

if __name__ == "__main__":
    main()
