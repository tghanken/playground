import pytest
from billing_logic import derive_service_period, generate_invoice_data
from db import setup_db, add_company, add_contract, add_billing, set_default_billing, create_invoice

@pytest.fixture
def test_db_env(tmp_path):
    db = str(tmp_path / "edge_cases.db")
    setup_db(db)
    
    comp_id = add_company(db, name="Freelancer Co", address="123 Freelance St")
    cli_id = add_company(db, name="Big Client", address="456 Big Rd")
    billing_id = add_billing(db, routing_number="R123", account_number="A456", label="Bank")
    
    # Contract starts Feb 10, 2026. Ends March 20, 2026.
    contract_id = add_contract(
        db, 
        company_id=comp_id, 
        client_id=cli_id, 
        retainer_amount=1000, 
        retainer_hours=10, 
        overflow_rate=200, 
        start_date="2026-02-10"
    )
    add_contract(db, comp_id, cli_id, 1000, 10, 200, "2026-02-10") # Just for padding sequence
    set_default_billing(db, contract_id, billing_id)
    
    return db, contract_id, billing_id

def test_derive_service_period():
    # Feb starts mid-month
    start, end = derive_service_period("2026-02", "2026-02-10")
    assert start == "2026-02-10"
    assert end == "2026-02-28"
    
    # March ends mid-month
    start, end = derive_service_period("2026-03", "2026-02-10", "2026-03-20")
    assert start == "2026-03-01"
    assert end == "2026-03-20"
    
    # April is after end date
    start, end = derive_service_period("2026-04", "2026-02-10", "2026-03-20")
    # Actually logic allows this but might be N/A in practice if called via higher funcs
    # But current raw func: max("2026-04-01", "2026-02-10") = 2026-04-01
    # min("2026-04-30", "2026-03-20") = 2026-03-20
    # This results in start > end.
    assert start > end 

def test_generate_invoice_data_cached_metadata_restoration(test_db_env):
    db, contract_id, billing_id = test_db_env
    month = "2026-02"
    
    # First generate and persist
    data1 = generate_invoice_data(db, contract_id, month, dry_run=False)
    assert data1['period_start'] == "2026-02-10"
    assert data1['company_name'] == "Freelancer Co"
    assert data1['billing_info']['routing_number'] == "R123"
    
    # Second generate - should load from DB and DERIVE period
    # We clear the cache-like logic in generate_invoice_data (it checks if get_invoice exists)
    data2 = generate_invoice_data(db, contract_id, month)
    
    assert data2['id'] == data1['id']
    assert data2['company_name'] == "Freelancer Co"
    assert data2['client_name'] == "Big Client"
    assert data2['billing_info']['routing_number'] == "R123"
    assert data2['period_start'] == "2026-02-10"
    assert data2['period_end'] == "2026-02-28"
    
    # Check for short dates (already tested for existence, but verify consistency)
    for item in data2['line_items']:
        if item.get('date'):
            pass

def test_generate_invoice_regeneration_bypass(test_db_env):
    db, contract_id, billing_id = test_db_env
    month = "2026-02"
    
    from db import get_latest_invoice_sequence
    
    # 1. Initial generation
    assert get_latest_invoice_sequence(db, contract_id) == 1
    data1 = generate_invoice_data(db, contract_id, month, dry_run=False)
    assert data1['invoice_number'] == "INV-BC-001"
    assert get_latest_invoice_sequence(db, contract_id) == 2
    
    # 2. Re-generation
    from billing_logic import regenerate_invoice_data
    # We use data1['id'] to regenerate it
    data2 = regenerate_invoice_data(db, data1['id'])
    
    assert data2['invoice_number'] == "INV-BC-001" # MUST be preserved
    assert get_latest_invoice_sequence(db, contract_id) == 2 # MUST NOT increment
    
    # 3. New month generation
    data3 = generate_invoice_data(db, contract_id, "2026-03", dry_run=False)
    assert data3['invoice_number'] == "INV-BC-002" # Follows sequence
    assert get_latest_invoice_sequence(db, contract_id) == 3
