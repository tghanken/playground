import pytest
from db import setup_db, add_company, add_contract, add_billing, set_default_billing, create_invoice, get_invoice_by_id

def test_full_invoice_metadata_restoration(tmp_path):
    db = str(tmp_path / "metadata_test.db")
    setup_db(db)
    
    comp_id = add_company(db, name="Comp A", email="a@a.com", address="Addr A")
    cli_id = add_company(db, name="Cli B", email="b@b.com", address="Addr B")
    bill_id = add_billing(db, routing_number="R", account_number="A", label="L")
    
    contract_id = add_contract(db, comp_id, cli_id, 1000, 10, 200, "2024-01-01")
    set_default_billing(db, contract_id, bill_id)
    
    snapshot = {
        'contract_id': contract_id,
        'billing_id': bill_id,
        'invoice_month': '2024-05',
        'invoice_number': 'INV-TEST-001',
        'subtotal': 1000,
        'grand_total': 1000,
        'line_items': [
            {'date': '2024-05-01', 'description': 'Item 1', 'hours': 1, 'rate': 100, 'amount': 100}
        ]
    }
    
    invoice_id = create_invoice(db, snapshot, [])
    
    # Retrieve
    restored = get_invoice_by_id(db, invoice_id)
    
    assert restored is not None
    assert restored['company_name'] == "Comp A"
    assert restored['client_name'] == "Cli B"
    assert restored['billing_info']['routing_number'] == "R"
    assert restored['billing_info']['account_number'] == "A"
    assert restored['company_address'] == "Addr A"
    assert restored['client_email'] == "b@b.com"
    assert len(restored['line_items']) == 1
    assert restored['line_items'][0]['description'] == "Item 1"
