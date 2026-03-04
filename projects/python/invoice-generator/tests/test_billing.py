import pytest
from billing_logic import generate_invoice_data
from db import setup_db, add_contract, add_billing, set_default_billing, log_work, get_latest_invoice_sequence, add_company

@pytest.fixture
def test_db_for_billing(tmp_path):
    # Setting up an in-memory or temp DB for our billing tests
    db_path = tmp_path / "billing_test.db"
    db = str(db_path)
    setup_db(db)
    
    billing_id = add_billing(db, routing_number="123", account_number="456", label="Test")
    
    comp_id = add_company(db, name="Test Co")
    cli_id = add_company(db, name="Acme")

    contract_id = add_contract(
        db, 
        company_id=comp_id, 
        client_id=cli_id, 
        retainer_amount=1000, 
        retainer_hours=10, 
        overflow_rate=150, 
        start_date="2024-01-01"
    )
    set_default_billing(db, contract_id, billing_id)
    
    yield db, contract_id, billing_id

def test_generate_invoice_under_retainer(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing
    
    # Log 5 hours (under 10 hour retainer)
    log_work(db, contract_id, "Config DB", 5.0, "2024-05-15")
    
    # Generate data snapshot (dry run implicitly by just getting the data)
    snapshot = generate_invoice_data(db, contract_id, "2024-05")
    
    # Should have 2 line items: 1 for the retainer fee itself, 1 for the covered work
    assert len(snapshot['line_items']) == 2
    
    retainer_item = snapshot['line_items'][0]
    assert "Retainer Fee" in retainer_item['description']
    assert retainer_item['amount'] == 1000.0
    
    work_item = snapshot['line_items'][1]
    assert "[Covered by Retainer]" in work_item['description']
    assert work_item['amount'] == 0.0
    
    assert snapshot['subtotal'] == 1000.0
    assert snapshot['grand_total'] == 1000.0
    assert snapshot['invoice_number'] == "INV-A-001"

def test_generate_invoice_over_retainer(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing
    
    # Log 12 hours total (2 hours overage)
    log_work(db, contract_id, "Task 1", 8.0, "2024-05-10")
    log_work(db, contract_id, "Task 2", 4.0, "2024-05-15")
    
    snapshot = generate_invoice_data(db, contract_id, "2024-05")
    
    # Retainer covers 10 hours. Task 1 (8 hours) is fully covered.
    # Task 2 (4 hours) has 2 hours covered, 2 hours overage.
    
    assert snapshot['subtotal'] == 1000.0 + (2.0 * 150.0) # 1300.0
    
    # Check that Task 2 got split or logged perfectly
    overage_items = [item for item in snapshot['line_items'] if item['amount'] > 0 and 'Retainer Fee' not in item['description']]
    assert len(overage_items) == 1
    assert overage_items[0]['hours'] == 2.0
    assert overage_items[0]['rate'] == 150.0
    assert overage_items[0]['amount'] == 300.0

def test_discounts_and_prepaid(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing
    
    log_work(db, contract_id, "Task 1", 15.0, "2024-05-10") # 5 hours overage = $750. subtotal = $1750
    
    # Test flat discount
    snapshot_flat = generate_invoice_data(db, contract_id, "2024-05", prepaid=250.0, discount=100.0)
    # subtotal = 1750. prepaid = 250 -> 1500. discount = 100 -> 1400.
    assert snapshot_flat['subtotal'] == 1750.0
    assert snapshot_flat['grand_total'] == 1400.0
    
    # Test percent discount
    snapshot_percent = generate_invoice_data(db, contract_id, "2024-05", prepaid=250.0, discount_percent=10.0)
    # subtotal = 1750. prepaid = 250 -> 1500. 10% discount -> 150. grand total = 1350.
    assert snapshot_percent['subtotal'] == 1750.0
    assert snapshot_percent['grand_total'] == 1350.0

def test_prorated_retainer(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing
    
    # Log 5 hours (over the PRORATED 4 hours retainer)
    log_work(db, contract_id, "Task", 5.0, "2024-05-10")
    
    snapshot = generate_invoice_data(
        db, contract_id, "2024-05", 
        prorated_retainer_amount=500.0, 
        prorated_retainer_hours=4.0
    )
    
    # Subtotal = 500 (prorated retainer) + 1 hour overage * 150 = 650
    assert snapshot['subtotal'] == 650.0
    assert snapshot['line_items'][0]['description'] == 'Prorated Retainer Fee (4.0 hours included)'
    assert snapshot['line_items'][0]['amount'] == 500.0
    assert snapshot['line_items'][0]['hours'] == 4.0

def test_invoice_sequence_increments(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing
    
    # Mocking generating two sequence numbers
    assert get_latest_invoice_sequence(db, contract_id) == 1
    generate_invoice_data(db, contract_id, "2024-05", dry_run=False) # Should increment to 2
    assert get_latest_invoice_sequence(db, contract_id) == 2

def test_line_item_ordering(test_db_for_billing):
    db, contract_id, billing_id = test_db_for_billing

    # Out of order insertion
    log_work(db, contract_id, "Late Task", 6.0, "2024-05-20")    # Overflows 1 hr
    log_work(db, contract_id, "Mid Task", 4.0, "2024-05-15")     # Reaches retainer 10 limit exactly
    log_work(db, contract_id, "Early Task", 5.0, "2024-05-01")   # First chronological task (5 hrs)

    snapshot = generate_invoice_data(db, contract_id, "2024-05")
    items = snapshot['line_items']

    # We expect 5 items:
    # 1. Retainer
    # 2. [Covered] Early Task (2024-05-01) - 5 hrs
    # 3. [Covered] Mid Task (2024-05-15) - 4 hrs
    # 4. [Covered] Late Task (2024-05-20) - 1 hr (completes the 10 hr retainer)
    # 5. [Overage] Late Task (2024-05-20) - 5 hrs 
    
    assert len(items) == 5

    assert items[0]['is_retainer'] is True
    
    # Check covered rendering chronology
    assert items[1]['description'] == "[Covered by Retainer] Early Task"
    assert items[1]['hours'] == 5.0

    assert items[2]['description'] == "[Covered by Retainer] Mid Task"
    assert items[2]['hours'] == 4.0

    assert items[3]['description'] == "[Covered by Retainer] Late Task"
    assert items[3]['hours'] == 1.0

    # Ensure overflow naturally followed
    assert items[4]['description'] == "Late Task"
    assert items[4]['hours'] == 5.0
    assert items[4]['amount'] == 5.0 * 150.0
