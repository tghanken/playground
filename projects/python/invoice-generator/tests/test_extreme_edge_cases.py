import pytest
from billing_logic import generate_invoice_data, derive_service_period
from db import setup_db, add_company, add_contract, add_billing, set_default_billing, log_work
from pdf_gen import generate_pdf
import os

@pytest.fixture
def extreme_db(tmp_path):
    db = str(tmp_path / "extreme.db")
    setup_db(db)
    return db

def test_micro_period_derivation():
    # Contract starts and ends within the same month
    # Feb 10 to Feb 15
    start, end = derive_service_period("2026-02", "2026-02-10", "2026-02-15")
    assert start == "2026-02-10"
    assert end == "2026-02-15"

def test_dormant_month_retainer_only(extreme_db):
    # No work logged, just retainer
    comp_id = add_company(extreme_db, name="Owner")
    cli_id = add_company(extreme_db, name="Client")
    bill_id = add_billing(extreme_db, routing_number="1", account_number="1")
    contract_id = add_contract(extreme_db, comp_id, cli_id, retainer_amount=1000, retainer_hours=10, overflow_rate=150, start_date="2026-01-01")
    set_default_billing(extreme_db, contract_id, bill_id)
    
    snapshot = generate_invoice_data(extreme_db, contract_id, "2026-03")
    
    # Should only have the retainer item
    assert len(snapshot['line_items']) == 1
    assert snapshot['line_items'][0]['is_retainer'] is True
    assert snapshot['grand_total'] == 1000.0

def test_missing_metadata_handling(extreme_db, tmp_path):
    # Company with NO address and NO email
    comp_id = add_company(extreme_db, name="Minimalist")
    cli_id = add_company(extreme_db, name="Shadow Corp")
    bill_id = add_billing(extreme_db, routing_number="1", account_number="1")
    contract_id = add_contract(extreme_db, comp_id, cli_id, retainer_amount=1000, retainer_hours=10, overflow_rate=150, start_date="2026-01-01")
    set_default_billing(extreme_db, contract_id, bill_id)
    
    snapshot = generate_invoice_data(extreme_db, contract_id, "2026-03")
    
    # Verify snapshot has None or empty strings
    assert snapshot['company_address'] is None
    assert snapshot['company_email'] is None
    
    # Verify PDF generation doesn't crash
    pdf_path = generate_pdf(snapshot, output_dir=str(tmp_path))
    assert os.path.exists(pdf_path)

def test_zeroed_proration(extreme_db):
    comp_id = add_company(extreme_db, name="Owner")
    cli_id = add_company(extreme_db, name="Client")
    bill_id = add_billing(extreme_db, routing_number="1", account_number="1")
    contract_id = add_contract(extreme_db, comp_id, cli_id, 1000, 10, overflow_rate=200, start_date="2026-01-01")
    set_default_billing(extreme_db, contract_id, bill_id)
    
    # Log 5 hours work
    log_work(extreme_db, contract_id, "Task", 5.0, "2026-03-05")
    
    # Case A: Prorated to $0 amount and 0 hours (effectively free month)
    snapshot_free = generate_invoice_data(
        extreme_db, contract_id, "2026-03",
        prorated_retainer_amount=0.0,
        prorated_retainer_hours=0.0
    )
    # 5 hours at overflow? Wait, if hours are 0, every hour is overflow.
    # overflow_rate is 200.
    # Subtotal should be 0 (retainer) + 5 * 200 (overage) = 1000
    assert snapshot_free['subtotal'] == 1000.0
    assert snapshot_free['line_items'][0]['amount'] == 0.0
