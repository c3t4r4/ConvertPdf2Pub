
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def create_test_pdf(filename):
    c = canvas.Canvas(filename, pagesize=letter)
    width, height = letter # 612, 792
    
    text = """
    This is the first paragraph of the chapter. It is a long paragraph designed to test 
    the line merging capabilities. We want to ensure that lines are joined correctly 
    and that no weird spacing issues occur.
    
    This is the second paragraph. It ends with a hy-
    phen to test the de-hyphenation logic clearly.
    """
    
    for i in range(1, 11): # 10 pages
        # Header
        c.setFont("Helvetica", 10)
        c.drawString(50, height - 30, f"Chapter One - Test Book - Page {i}")
        
        # Footer
        c.drawString(width/2 - 20, 30, f"{i}")
        
        # Body
        c.setFont("Times-Roman", 12)
        y = height - 100
        
        if i == 1:
            c.setFont("Times-Bold", 20)
            c.drawString(50, y, "Chapter 1")
            y -= 40
            c.setFont("Times-Roman", 12)
            
        lines = text.split('\n')
        for line in lines:
            if not line.strip(): 
                y -= 15
                continue
            c.drawString(50, y, line.strip())
            y -= 15
            
        c.showPage()
        
    c.save()

if __name__ == "__main__":
    create_test_pdf("test_book.pdf")
