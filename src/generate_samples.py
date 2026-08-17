"""
Sample Document Generator
Generates clean PDF, PNG image, and TXT sample documents covering multiple layouts
for Invoices, Receipts, and Purchase Orders as required by PRD Section 5.5 & Deliverables
"""

import os
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES_DIR = os.path.join(ROOT_DIR, "samples")
OUTPUTS_DIR = os.path.join(ROOT_DIR, "outputs")

def ensure_dirs():
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    os.makedirs(OUTPUTS_DIR, exist_ok=True)


def create_invoice_tabular_pdf():
    file_path = os.path.join(SAMPLES_DIR, "invoice_tabular_techcorp.pdf")
    doc = SimpleDocTemplate(file_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    # Title & Header
    story.append(Paragraph("<b>TAX INVOICE</b>", styles["Title"]))
    story.append(Spacer(1, 10))

    header_data = [
        [Paragraph("<b>Vendor:</b><br/>TechCorp Solutions Inc.<br/>100 Technology Way, Suite 400<br/>San Francisco, CA 94105", styles["Normal"]),
         Paragraph("<b>Invoice No:</b> INV-2026-001<br/><b>Issue Date:</b> 2026-08-15<br/><b>Due Date:</b> 2026-09-15<br/><b>Currency:</b> USD", styles["Normal"])]
    ]
    t_header = Table(header_data, colWidths=[270, 270])
    t_header.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor("#4A90E2"))
    ]))
    story.append(t_header)
    story.append(Spacer(1, 15))

    # Buyer
    story.append(Paragraph("<b>Bill To:</b> Acme Logistics Corp.<br/>500 Supply Chain Blvd, Austin, TX 78701", styles["Normal"]))
    story.append(Spacer(1, 15))

    # Table items
    items_data = [
        ["Description", "Qty", "Unit Price ($)", "Line Total ($)"],
        ["Cloud Architecture Consulting (Hours)", "10", "100.00", "1000.00"],
        ["Security Audit & Penetration Testing", "1", "500.00", "500.00"]
    ]
    t_items = Table(items_data, colWidths=[260, 60, 100, 120])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E293B")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
        ('PADDING', (0,0), (-1,-1), 6)
    ]))
    story.append(t_items)
    story.append(Spacer(1, 15))

    # Totals
    totals_data = [
        ["Subtotal:", "$1,500.00"],
        ["Tax (8%):", "$120.00"],
        ["Grand Total:", "$1,620.00"]
    ]
    t_totals = Table(totals_data, colWidths=[420, 120])
    t_totals.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('LINEABOVE', (0,-1), (-1,-1), 1, colors.black)
    ]))
    story.append(t_totals)

    doc.build(story)
    print(f"Created: {file_path}")


def create_invoice_narrative_pdf():
    file_path = os.path.join(SAMPLES_DIR, "invoice_narrative_freelance.pdf")
    doc = SimpleDocTemplate(file_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>APEX DIGITAL DESIGN</b>", styles["Heading1"]))
    story.append(Paragraph("Freelance UI/UX Statement & Invoice", styles["Heading2"]))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Invoice Ref:</b> INV-9942 &nbsp;&nbsp;|&nbsp;&nbsp; <b>Date:</b> 2026-08-10 &nbsp;&nbsp;|&nbsp;&nbsp; <b>Due Date:</b> 2026-09-01", styles["Normal"]))
    story.append(Paragraph("<b>Client:</b> Horizon Startup Studio (buyer@horizon.io)", styles["Normal"]))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Services Rendered:</b>", styles["Heading3"]))
    story.append(Paragraph("• Mobile App Design System Wireframing - 5 units @ $100.00 = $500.00", styles["Normal"]))
    story.append(Paragraph("• Prototype Animations & User Testing - 1 units @ $350.00 = $350.00", styles["Normal"]))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Summary Breakdown:</b>", styles["Heading3"]))
    story.append(Paragraph("Subtotal: $850.00", styles["Normal"]))
    story.append(Paragraph("Discount (Early Bird Promo): -$50.00", styles["Normal"]))
    story.append(Paragraph("<b>Grand Total: $800.00</b>", styles["Normal"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("<b>Payment Method:</b> Direct Wire Transfer (Bank Terms: Net 30)", styles["Normal"]))

    doc.build(story)
    print(f"Created: {file_path}")


def create_receipt_retail_png():
    file_path = os.path.join(SAMPLES_DIR, "receipt_retail_store.png")
    img = Image.new('RGB', (450, 600), color=(255, 255, 255))
    d = ImageDraw.Draw(img)

    lines = [
        "========================================",
        "          QUICKMART RETAIL STORE       ",
        "          Store #104 - Chicago, IL     ",
        "========================================",
        "Receipt #: REC-88410",
        "Date: 2026-08-14 14:32",
        "Cashier: Mark S.",
        "----------------------------------------",
        "ITEMS PURCHASED:",
        "Organic Coffee Beans    1   $15.50   $15.50",
        "Whole Dairy Milk        2   $ 3.50   $ 7.00",
        "Paper Towels 12-Pack    1   $ 2.00   $ 2.00",
        "----------------------------------------",
        "Subtotal:                   $24.50",
        "Tax (0%):                   $ 0.00",
        "TOTAL:                      $24.50",
        "----------------------------------------",
        "Payment Method: Visa Ending *4921",
        "Status: PAID IN FULL",
        "========================================",
        "        THANK YOU FOR SHOPPING!         "
    ]

    y = 20
    for line in lines:
        d.text((30, y), line, fill=(20, 20, 20))
        y += 24

    img.save(file_path)
    print(f"Created: {file_path}")


def create_receipt_digital_txt():
    file_path = os.path.join(SAMPLES_DIR, "receipt_digital_services.txt")
    content = """===================================================
CLOUDHOST INC. - DIGITAL RECEIPT
===================================================
Receipt Number: REC-2026-55
Issue Date: 2026-08-01
Vendor: CloudHost Inc., Seattle WA
Customer: DevOps Analytics Team

SERVICE DETAILS:
High-Memory Server Instance   1   $40.00   $40.00
Automated Backup Storage      1   $ 9.00   $ 9.00

FINANCIAL SUMMARY:
Subtotal: $49.00
Tax: $0.00
Grand Total: $49.00
Amount Paid: $49.00
Balance Due: $0.00

Payment Method: Credit Card (MasterCard *8812)
Payment Terms: Paid on Receipt
===================================================
"""
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created: {file_path}")


def create_po_standard_pdf():
    file_path = os.path.join(SAMPLES_DIR, "po_standard_enterprise.pdf")
    doc = SimpleDocTemplate(file_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>PURCHASE ORDER</b>", styles["Title"]))
    story.append(Spacer(1, 10))

    header_data = [
        [Paragraph("<b>Buyer:</b> Global Tech Industries<br/>700 Enterprise Way, Boston MA", styles["Normal"]),
         Paragraph("<b>PO Number:</b> PO-90042<br/><b>Issue Date:</b> 2026-08-12<br/><b>Terms:</b> Net 30", styles["Normal"])]
    ]
    story.append(Table(header_data, colWidths=[270, 270]))
    story.append(Spacer(1, 15))

    story.append(Paragraph("<b>Vendor:</b> DataGear Systems Corp.<br/>12 Network Lane, San Jose CA", styles["Normal"]))
    story.append(Spacer(1, 15))

    items_data = [
        ["Item Description", "Qty", "Unit Price ($)", "Line Total ($)"],
        ["Enterprise Server Rack Chassis 4U", "2", "2000.00", "4000.00"],
        ["10GbE Network Interface Cards", "7", "200.00", "1400.00"]
    ]
    t_items = Table(items_data, colWidths=[260, 60, 100, 120])
    t_items.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#0F172A")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.gray),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT')
    ]))
    story.append(t_items)
    story.append(Spacer(1, 15))

    totals_data = [
        ["Subtotal:", "$5,400.00"],
        ["Tax:", "$0.00"],
        ["Grand Total:", "$5,400.00"]
    ]
    story.append(Table(totals_data, colWidths=[420, 120]))
    doc.build(story)
    print(f"Created: {file_path}")


def create_po_grid_manufacturing_pdf():
    file_path = os.path.join(SAMPLES_DIR, "po_grid_manufacturing.pdf")
    doc = SimpleDocTemplate(file_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph("<b>PURCHASE ORDER - MANUFACTURING DIVISION</b>", styles["Heading1"]))
    story.append(Spacer(1, 10))

    header_data = [
        [Paragraph("<b>PO #:</b> PO-2026-881<br/><b>Date:</b> 2026-08-14<br/><b>Currency:</b> USD", styles["Normal"]),
         Paragraph("<b>Buyer:</b> Precision Parts LLC<br/><b>Vendor:</b> Steelworks Alloy Co.", styles["Normal"])]
    ]
    story.append(Table(header_data, colWidths=[270, 270]))
    story.append(Spacer(1, 15))

    items_data = [
        ["Description", "Qty", "Unit Price ($)", "Line Total ($)"],
        ["Stainless Steel Rods 20mm", "100", "20.00", "2000.00"],
        ["Aluminum Sheets 4x8", "12", "100.00", "1200.00"]
    ]
    t_items = Table(items_data, colWidths=[260, 60, 100, 120])
    t_items.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT')
    ]))
    story.append(t_items)
    story.append(Spacer(1, 15))

    totals_data = [
        ["Subtotal:", "$3,200.00"],
        ["Tax (8%):", "$256.00"],
        ["Shipping:", "$100.00"],
        ["Grand Total:", "$3,556.00"]
    ]
    story.append(Table(totals_data, colWidths=[420, 120]))
    doc.build(story)
    print(f"Created: {file_path}")


def create_invoice_jpg():
    """Creates a high-resolution JPG invoice image for testing image-based extraction."""
    file_path = os.path.join(SAMPLES_DIR, "invoice_image_globaltech.jpg")
    W, H = 800, 1050
    img = Image.new('RGB', (W, H), color=(255, 255, 255))
    d = ImageDraw.Draw(img)

    # Header bar
    d.rectangle([0, 0, W, 80], fill=(15, 23, 42))
    d.text((30, 20), "GLOBALTECH SOLUTIONS", fill=(255, 255, 255))
    d.text((30, 45), "Enterprise Software Services", fill=(148, 163, 184))
    d.text((550, 20), "TAX INVOICE", fill=(99, 179, 237))

    # Invoice metadata
    d.line([0, 80, W, 80], fill=(79, 70, 229), width=3)
    d.text((30, 100), "Invoice Number:", fill=(100, 116, 139))
    d.text((200, 100), "INV-2026-GTL-007", fill=(15, 23, 42))
    d.text((30, 125), "Issue Date:", fill=(100, 116, 139))
    d.text((200, 125), "2026-08-15", fill=(15, 23, 42))
    d.text((30, 150), "Due Date:", fill=(100, 116, 139))
    d.text((200, 150), "2026-09-15", fill=(15, 23, 42))
    d.text((30, 175), "Currency:", fill=(100, 116, 139))
    d.text((200, 175), "USD", fill=(15, 23, 42))

    # Divider
    d.line([30, 205, W-30, 205], fill=(226, 232, 240), width=1)

    # Bill From / Bill To
    d.text((30, 220), "FROM:", fill=(79, 70, 229))
    d.text((30, 242), "GlobalTech Solutions Inc.", fill=(15, 23, 42))
    d.text((30, 262), "45 Innovation Blvd, Austin TX 78701", fill=(100, 116, 139))

    d.text((420, 220), "BILL TO:", fill=(79, 70, 229))
    d.text((420, 242), "Nexus Retail Corp.", fill=(15, 23, 42))
    d.text((420, 262), "12 Commerce St, New York NY 10001", fill=(100, 116, 139))

    # Line items header
    d.rectangle([30, 300, W-30, 330], fill=(15, 23, 42))
    d.text((40,  308), "Description",   fill=(255, 255, 255))
    d.text((430, 308), "Qty",            fill=(255, 255, 255))
    d.text((510, 308), "Unit Price",     fill=(255, 255, 255))
    d.text((640, 308), "Line Total",     fill=(255, 255, 255))

    # Line items rows
    items = [
        ("ERP Integration Module License",   "2",  "$1,200.00", "$2,400.00"),
        ("Annual Support & Maintenance",      "1",  "$  500.00", "$  500.00"),
        ("Staff Training Workshop (2 days)",  "3",  "$  150.00", "$  450.00"),
    ]
    row_colors = [(255, 255, 255), (241, 245, 249)]
    y = 335
    for i, (desc, qty, up, lt) in enumerate(items):
        d.rectangle([30, y, W-30, y+28], fill=row_colors[i % 2])
        d.text((40,  y+6), desc, fill=(15, 23, 42))
        d.text((430, y+6), qty,  fill=(15, 23, 42))
        d.text((510, y+6), up,   fill=(15, 23, 42))
        d.text((640, y+6), lt,   fill=(15, 23, 42))
        y += 28

    # Totals section
    d.line([30, y+10, W-30, y+10], fill=(226, 232, 240), width=1)
    d.text((500, y+20), "Subtotal:",   fill=(100, 116, 139))
    d.text((640, y+20), "$3,350.00",   fill=(15, 23, 42))
    d.text((500, y+45), "Tax (8%):",   fill=(100, 116, 139))
    d.text((640, y+45), "$  268.00",   fill=(15, 23, 42))
    d.line([490, y+65, W-30, y+65], fill=(15, 23, 42), width=1)
    d.text((500, y+72), "Grand Total:",fill=(15, 23, 42))
    d.text((640, y+72), "$3,618.00",   fill=(79, 70, 229))

    # Footer
    d.rectangle([0, H-60, W, H], fill=(248, 250, 252))
    d.text((30, H-45), "Payment Method: Wire Transfer  |  Terms: Net 30  |  Thank you for your business!", fill=(100, 116, 139))

    img.save(file_path, "JPEG", quality=95)
    print(f"Created: {file_path}")


def generate_all():
    ensure_dirs()
    create_invoice_tabular_pdf()
    create_invoice_narrative_pdf()
    create_receipt_retail_png()
    create_receipt_digital_txt()
    create_po_standard_pdf()
    create_po_grid_manufacturing_pdf()
    create_invoice_jpg()
    print("All sample documents generated successfully.")

if __name__ == "__main__":
    generate_all()
