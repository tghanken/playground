import pytest
from db import setup_db, add_company, add_contract, add_billing, set_default_billing, log_work, list_work_logs, create_invoice

@pytest.fixture
def work_db(tmp_path):
    db = str(tmp_path / "work.db")
    setup_db(db)
    return db

def test_list_work_logs_filters(work_db):
    comp_id = add_company(work_db, name="Freelancer Co")
    cli_id = add_company(work_db, name="Big Client")
    bill_id = add_billing(work_db, routing_number="R1", account_number="A1")
    contract_id = add_contract(work_db, comp_id, cli_id, 1000, 10, 200, "2026-01-01")
    set_default_billing(work_db, contract_id, bill_id)
    
    # Log 3 entries
    log_work(work_db, contract_id, "Work 1", 1.0, "2026-02-01")
    log_work(work_db, contract_id, "Work 2", 2.0, "2026-02-15")
    log_work(work_db, contract_id, "Work 3", 3.0, "2026-03-01")
    
    # 1. List all
    all_logs = list_work_logs(work_db)
    assert len(all_logs) == 3
    assert all_logs[0]['description'] == "Work 3" # Descending order
    
    # 2. Filter by month
    feb_logs = list_work_logs(work_db, month="2026-02")
    assert len(feb_logs) == 2
    assert all(l['date_worked'].startswith("2026-02") for l in feb_logs)
    
    # 3. Filter by unbilled
    # Create an invoice for Work 1 and Work 2
    snapshot = {
        'contract_id': contract_id,
        'billing_id': bill_id,
        'invoice_month': '2026-02',
        'invoice_number': 'INV-BC-001',
        'subtotal': 300,
        'grand_total': 300,
        'line_items': []
    }
    create_invoice(work_db, snapshot, [1, 2]) # IDs are 1 and 2
    
    unbilled = list_work_logs(work_db, unbilled_only=True)
    assert len(unbilled) == 1
    assert unbilled[0]['description'] == "Work 3"
    
    # 4. Filter by contract (using a dummy second contract)
    contract_id_2 = add_contract(work_db, comp_id, cli_id, 500, 5, 100, "2026-01-01")
    log_work(work_db, contract_id_2, "Work 4", 4.0, "2026-03-05")
    
    c2_logs = list_work_logs(work_db, contract_id=contract_id_2)
    assert len(c2_logs) == 1
    assert c2_logs[0]['description'] == "Work 4"
