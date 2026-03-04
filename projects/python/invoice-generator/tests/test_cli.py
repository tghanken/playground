import pytest
import argparse
from cli import parse_args, valid_date

def test_valid_date():
    # Valid date format
    assert valid_date("2024-05-30") == "2024-05-30"
    
    # Other parsed formats
    assert valid_date("05/30/2024") == "2024-05-30"
    assert valid_date("May 30, 2024") == "2024-05-30"
    
    # Invalid formats
    with pytest.raises(argparse.ArgumentTypeError):
        valid_date("not a date")

def test_add_contract_args():
    parser, args = parse_args([
        'add', 'contract',
        '--company-id', '1',
        '--client-id', '2',
        '--retainer-amount', '5000',
        '--retainer-hours', '20',
        '--overflow-rate', '200',
        '--start-date', '2024-01-01'
    ])
    assert args.command == 'add'
    assert args.subcommand == 'contract'
    assert args.company_id == 1
    assert args.client_id == 2
    assert args.retainer_amount == 5000.0

def test_modify_contract_args():
    parser, args = parse_args([
        'modify', 'contract', '1',
        '--retainer-amount', '6000'
    ])
    assert args.command == 'modify'
    assert args.subcommand == 'contract'
    assert args.contract_id == 1
    assert args.retainer_amount == 6000.0
    assert args.company_id is None

def test_end_contract_args():
    parser, args = parse_args([
        'end', 'contract', '1',
        '--end-date', '2024-12-31'
    ])
    assert args.command == 'end'
    assert args.subcommand == 'contract'
    assert args.contract_id == 1
    assert args.end_date == '2024-12-31'

def test_add_billing_args():
    parser, args = parse_args([
        'add', 'billing',
        '--routing-number', '123',
        '--account-number', '456',
        '--label', 'Primary'
    ])
    assert args.command == 'add'
    assert args.subcommand == 'billing'
    assert args.routing_number == '123'
    assert args.label == 'Primary'

def test_set_default_billing_args():
    parser, args = parse_args([
        'set', 'default', 'billing', '1', '2'
    ])
    assert args.command == 'set'
    # we can construct the parser however we want, but letting argparse handle the nested subcommands
    assert args.contract_id == 1
    assert args.billing_id == 2

def test_log_work_args():
    parser, args = parse_args([
        'log', 'work', '1',
        '--description', 'Fixed stuff',
        '--hours', '3.5'
    ])
    assert args.command == 'log'
    assert args.subcommand == 'work'
    assert args.contract_id == 1
    assert args.hours == 3.5

def test_generate_invoice_mutually_exclusive_discounts():
    with pytest.raises(SystemExit):
        parse_args([
            'generate', 'invoice', '1',
            '--month', '2024-05',
            '--discount', '50',
            '--discount-percent', '10'
        ])

def test_generate_invoice_args():
    parser, args = parse_args([
        'generate', 'invoice', '1',
        '--month', '2024-05',
        '--discount', '50'
    ])
    assert args.command == 'generate'
    assert args.subcommand == 'invoice'
    assert args.contract_id == 1
    assert args.month == '2024-05'
    assert args.discount == 50.0

def test_regenerate_invoice_args():
    parser, args = parse_args([
        'regenerate', 'invoice', '1',
        '--discount-percent', '10'
    ])
    assert args.command == 'regenerate'
    assert args.subcommand == 'invoice'
    assert args.invoice_id == 1
    assert args.discount_percent == 10.0

def test_list_work_args():
    parser, args = parse_args([
        'list', 'work',
        '--contract-id', '1',
        '--month', '2026-02',
        '--unbilled'
    ])
    assert args.command == 'list'
    assert args.subcommand == 'work'
    assert args.contract_id == 1
    assert args.month == '2026-02'
    assert args.unbilled is True
