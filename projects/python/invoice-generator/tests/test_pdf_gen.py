import pytest
from pdf_gen import generate_pdf

def test_generate_pdf_success(tmp_path):
    output_pdf = tmp_path / "output.pdf"
    
    invoice_data = {
        'company_name': 'My Consulting Co',
        'company_email': 'me@consulting.com',
        'company_address': '123 Fake St.',
        'client_name': 'Acme Corp',
        'client_email': 'billing@acme.com',
        'client_address': '100 Client Way',
        'invoice_number': 'INV-A-001',
        'invoice_month': '2024-05',
        'period_start': '2024-05-01',
        'period_end': '2024-05-31',
        'line_items': [
            {'description': 'Retainer Fee (20.0 hours included)', 'hours': 20.0, 'rate': 0.0, 'amount': 5000.0},
            {'description': '[Covered by Retainer] Configured DB', 'hours': 3.0, 'rate': 0.0, 'amount': 0.0},
            {'description': 'Extra Feature', 'hours': 5.0, 'rate': 200.0, 'amount': 1000.0}
        ],
        'subtotal': 6000.0,
        'discount_amount': 500.0,
        'prepaid_credit': 0.0,
        'grand_total': 5500.0,
        'billing_info': {
            'label': 'Primary Checking',
            'routing_number': '123456789',
            'account_number': '987654321'
        }
    }

    output_pdf = tmp_path / f"{invoice_data['invoice_number']}.pdf"

    result = generate_pdf(invoice_data, output_dir=str(tmp_path))
    
    assert result == str(output_pdf)
    assert output_pdf.exists()
    assert output_pdf.stat().st_size > 0
