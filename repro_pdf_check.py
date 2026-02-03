
import os
import glob
import sys

def log(message):
    with open("repro.log", "a") as f:
        f.write(message + "\n")

def test_pdf_extraction(directory):
    if os.path.exists("repro.log"):
        os.remove("repro.log")
        
    log(f"Searching for PDFs in {directory}...")
    pdf_files = glob.glob(os.path.join(directory, "**/*.pdf"), recursive=True)
    
    if not pdf_files:
        log("No PDF files found.")
        return

    try:
        import pypdf
        from pypdf import PdfReader
        log(f"pypdf version: {pypdf.__version__}")
    except ImportError:
        log("Error: pypdf is not installed.")
        return

    for file_path in pdf_files:
        log(f"\nTesting file: {file_path}")
        try:
            reader = PdfReader(file_path)
            num_pages = len(reader.pages)
            log(f"  Pages: {num_pages}")
            
            # Try to read the first 5 pages
            text_preview = ""
            extracted_pages = 0
            for i, page in enumerate(reader.pages[:5]):
                try:
                    text = page.extract_text()
                    if text:
                        text_preview += text[:100] + "..." # First 100 chars
                        extracted_pages += 1
                except Exception as e:
                    log(f"  Error extracting text from page {i}: {e}")
            
            if extracted_pages > 0:
                log(f"  Successfully extracted text from {extracted_pages} of first 5 pages.")
                log(f"  Preview: {text_preview.replace('\n', ' ')}")
            else:
                log("  WARNING: No text extracted from first 5 pages. This might be a scanned PDF or extraction failed.")
                
        except Exception as e:
            log(f"  Error reading file: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]
    else:
        target_dir = "."
    test_pdf_extraction(target_dir)
