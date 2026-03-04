import pytest
import sqlite3
import os
from db import setup_db, add_contract, add_billing, set_default_billing, get_contract

@pytest.fixture
def test_db(tmp_path):
    db_path = tmp_path / "test.db"
    
    # Setup tables
    setup_db(str(db_path))
    
    yield str(db_path)
    
    # Cleanup (fixture does this automatically via tmp_path, but explicitly closing connections in reality)

def test_setup_db(test_db):
    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    assert 'companies' in tables
    assert 'contracts' in tables
    assert 'billing_info' in tables
    assert 'work_logs' in tables
    assert 'invoices' in tables
    assert 'invoice_line_items' in tables

def test_add_contract_and_billing(test_db):
    from db import add_company

    company_id = add_company(test_db, name="Test Co", email="test@test.com")
    client_id = add_company(test_db, name="Client Co", address="123 Client St")

    contract_id = add_contract(
        test_db, 
        company_id=company_id, 
        client_id=client_id, 
        retainer_amount=5000, 
        retainer_hours=20, 
        overflow_rate=200, 
        start_date="2024-01-01"
    )
    
    assert contract_id == 1
    
    billing_id = add_billing(
        test_db,
        routing_number="123",
        account_number="456",
        label="Test"
    )
    
    assert billing_id == 1
    
    set_default_billing(test_db, contract_id, billing_id)
    
    contract = get_contract(test_db, contract_id)
    assert contract['default_billing_id'] == billing_id
    assert contract['next_invoice_sequence'] == 1
