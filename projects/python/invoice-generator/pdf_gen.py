from datetime import datetime, timedelta
from fpdf import FPDF
from fpdf.enums import XPos, YPos
import os
import textwrap

# Clean Slate Design Tokens
PRIMARY = (0, 85, 255)      # #0055FF Electric Blue
BG = (255, 255, 255)       # #FFFFFF
SURFACE = (244, 246, 248)  # #F4F6F8
TEXT = (17, 17, 17)        # #111111 Near Black
MUTED = (136, 153, 166)    # #8899A6 Slate Grey
BORDER = (229, 233, 239)   # #E5E9EF

class InvoicePDF(FPDF):
    def __init__(self, invoice_data):
        super().__init__()
        self.data = invoice_data
        self.set_margins(15, 20, 15)

    def header(self):
        # 1. Header Meta (Simplified)
        self.set_xy(15, 15)
        self.set_font("courier", "", 10)
        self.set_text_color(*MUTED)
        self.cell(0, 6, f"INVOICE #{self.data['invoice_number']}", align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        # 2. Hero Amount (Grand Total)
        self.set_font("helvetica", "B", 42)
        self.set_text_color(*TEXT)
        total_due = self.data['grand_total']
        amount_str = f"${total_due:,.2f}"
        self.cell(0, 18, amount_str, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        self.ln(10)

def generate_pdf(invoice_data, output_dir=None):
    if not output_dir:
        output_dir = "."
    os.makedirs(output_dir, exist_ok=True)
    output_filename = os.path.join(output_dir, f"{invoice_data['invoice_number']}.pdf")

    pdf = InvoicePDF(invoice_data)
    pdf.add_page()
    
    # --- ADDRESS BLOCKS ---
    curr_y = pdf.get_y()
    
    # Bill From (Left)
    pdf.set_xy(15, curr_y)
    pdf.set_font("helvetica", "B", 8)
    pdf.set_text_color(*MUTED)
    pdf.cell(90, 6, "BILL FROM", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", "B", 10)
    pdf.set_text_color(*TEXT)
    pdf.cell(90, 5, invoice_data.get('company_name', ''), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("helvetica", "", 9)
    pdf.set_text_color(*MUTED)
    if invoice_data.get('company_address'):
        for line in textwrap.wrap(invoice_data['company_address'], width=45):
            pdf.cell(90, 4, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if invoice_data.get('company_email'):
        pdf.cell(90, 4, invoice_data['company_email'], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
    left_y = pdf.get_y()

    # Billed To (Right)
    pdf.set_xy(110, curr_y)
    pdf.set_font("helvetica", "B", 8)
    pdf.set_text_color(*MUTED)
    pdf.cell(85, 6, "BILLED TO", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_xy(110, pdf.get_y())
    pdf.set_font("helvetica", "B", 10)
    pdf.set_text_color(*TEXT)
    pdf.cell(85, 5, invoice_data.get('client_name', ''), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_xy(110, pdf.get_y())
    pdf.set_font("helvetica", "", 9)
    pdf.set_text_color(*MUTED)
    if invoice_data.get('client_address'):
        for line in textwrap.wrap(invoice_data['client_address'], width=45):
            pdf.set_xy(110, pdf.get_y())
            pdf.cell(85, 4, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    if invoice_data.get('client_email'):
        pdf.set_xy(110, pdf.get_y())
        pdf.cell(85, 4, invoice_data['client_email'], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    right_y = pdf.get_y()
    pdf.set_y(max(left_y, right_y) + 8)

    # --- DATES & PERIOD Section ---
    curr_y = pdf.get_y()
    pdf.set_draw_color(*BORDER)
    pdf.line(15, curr_y, 195, curr_y)
    pdf.ln(2)
    
    pdf.set_font("helvetica", "B", 8)
    pdf.set_text_color(*MUTED)
    pdf.cell(60, 6, "DATE ISSUED", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(60, 6, "DUE DATE", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(60, 6, "SERVICE PERIOD", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    now = datetime.now()
    due = now + timedelta(days=30)
    pdf.set_font("courier", "", 9)
    pdf.set_text_color(*TEXT)
    pdf.cell(60, 5, now.strftime('%Y/%m/%d'), new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(60, 5, due.strftime('%Y/%m/%d'), new_x=XPos.RIGHT, new_y=YPos.TOP)
    
    period = "N/A"
    if invoice_data.get('period_start') and invoice_data.get('period_end'):
        p_start = invoice_data['period_start'].replace('-', '/')
        p_end = invoice_data['period_end'].replace('-', '/')
        period = f"{p_start} - {p_end}"
    pdf.cell(60, 5, period, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    
    pdf.ln(4)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(6)

    # --- 5-COLUMN REFINED TABLE ---
    pdf.set_fill_color(*SURFACE)
    pdf.set_font("helvetica", "B", 8)
    pdf.set_text_color(*MUTED)
    
    pdf.cell(12, 8, "DATE", fill=True)
    pdf.cell(100, 8, "DESCRIPTION", fill=True)
    pdf.cell(15, 8, "HRS", align="C", fill=True)
    pdf.cell(28, 8, "RATE", align="C", fill=True)
    pdf.cell(25, 8, "AMOUNT", align="R", fill=True)
    pdf.ln(8)
    
    # Body Rows
    pdf.set_draw_color(*BORDER)
    for item in invoice_data['line_items']:
        raw_date = item.get('date') or ""
        short_date = ""
        if raw_date:
            try:
                dt_obj = datetime.strptime(raw_date, '%Y-%m-%d')
                short_date = dt_obj.strftime('%-m/%-d')
            except:
                short_date = raw_date.replace('-', '/')
        
        desc = item.get('description', '')
        hours = float(item.get('hours') or 0)
        rate = float(item.get('rate') or 0)
        amount = float(item.get('amount') or 0)
        
        desc_lines = textwrap.wrap(desc, width=60)
        if not desc_lines: desc_lines = [""]
        
        # Normalize top padding for every row
        pdf.ln(2) 
        row_h = 6 if len(desc_lines) == 1 else 5
        
        for i, line in enumerate(desc_lines):
            if i == 0:
                pdf.set_font("courier", "", 9)
                pdf.set_text_color(*TEXT)
                pdf.cell(12, row_h, short_date)
                
                pdf.set_font("helvetica", "B", 10)
                pdf.cell(100, row_h, line)
                
                pdf.set_font("courier", "", 9)
                if hours > 0:
                    pdf.cell(15, row_h, f"{hours:,.1f}", align="C")
                else:
                    pdf.cell(15, row_h, "-", align="C")
                
                if item.get('is_retainer'):
                    pdf.cell(28, row_h, "Retainer", align="C")
                else:
                    pdf.cell(28, row_h, f"${rate:,.0f}/hr", align="C")
                
                pdf.cell(25, row_h, f"${amount:,.2f}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            else:
                pdf.cell(12, row_h, "")
                pdf.set_font("helvetica", "B", 10)
                pdf.cell(100, row_h, line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        
        pdf.ln(1) # Gap before line
        pdf.line(15, pdf.get_y(), 195, pdf.get_y())
        pdf.ln(1) # Gap after line

    # --- FOOTER Section (Totals + Payment Method) ---
    pdf.ln(5)
    footer_start_y = pdf.get_y()
    
    # 1. Payment Method (Left)
    binfo = invoice_data.get('billing_info', {})
    if binfo:
        pdf.set_font("helvetica", "B", 8)
        pdf.set_text_color(*MUTED)
        pdf.cell(100, 6, "PAYMENT METHOD", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("helvetica", "", 8)
        details = []
        if binfo.get('label'): details.append(binfo['label'])
        if binfo.get('routing_number'): details.append(f"Routing: {binfo['routing_number']}")
        if binfo.get('account_number'): details.append(f"Account: {binfo['account_number']}")
        pdf.multi_cell(100, 4, " | ".join(details))
    
    # 2. Totals Block (Right) - Reset to same start Y
    pdf.set_xy(15, footer_start_y)
    
    def render_total(label, value, is_bold=False, color=TEXT, font_size=9):
        pdf.set_font("helvetica", "B" if is_bold else "", 8)
        pdf.set_text_color(*MUTED)
        pdf.set_x(15)
        pdf.cell(155, 6, label.upper(), align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("courier", "B" if is_bold else "", font_size)
        pdf.set_text_color(*color)
        pdf.cell(25, 6, f"{value}", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    render_total("Subtotal", f"${invoice_data['subtotal']:,.2f}")
    if invoice_data.get('discount_amount', 0) > 0:
        render_total("Discount", f"-${invoice_data['discount_amount']:,.2f}")
    if invoice_data.get('prepaid_credit', 0) > 0:
        render_total("Prepaid", f"-${invoice_data['prepaid_credit']:,.2f}")
    
    # Inline Grand Total
    pdf.ln(2)
    current_y = pdf.get_y()
    pdf.set_draw_color(*PRIMARY)
    pdf.line(110, current_y, 195, current_y)
    pdf.ln(2)
    render_total("Grand Total Due", f"${invoice_data['grand_total']:,.2f}", is_bold=True, color=PRIMARY, font_size=11)

    pdf.output(output_filename)
    return output_filename
