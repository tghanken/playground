import argparse
import os
from datetime import datetime
import dateutil.parser

def valid_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        try:
            parsed_date = dateutil.parser.parse(s)
            return parsed_date.strftime("%Y-%m-%d")
        except (ValueError, TypeError, OverflowError):
            raise argparse.ArgumentTypeError(f"Not a valid date: '{s}'. Could not parse as a recognizable date.")

def parse_args(args=None):
    parser = argparse.ArgumentParser(description="Consulting Contract Manager CLI")
    
    # Global options
    parser.add_argument('--db', default=os.environ.get('CONTRACTS_DB_PATH', 'contracts.db'), help='Path to the SQLite database (default: contracts.db or $CONTRACTS_DB_PATH)')
    
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # --- ADD ---
    parser_add = subparsers.add_parser('add', help='Add a new record')
    add_subs = parser_add.add_subparsers(dest="subcommand", required=True)
    
    add_company = add_subs.add_parser('company', help='Add a company')
    add_company.add_argument('--name', required=True)
    add_company.add_argument('--email')
    add_company.add_argument('--address')

    add_contract = add_subs.add_parser('contract', help='Add a contract')
    add_contract.add_argument('--company-id', type=int, required=True)
    add_contract.add_argument('--client-id', type=int, required=True)
    add_contract.add_argument('--retainer-amount', type=float, required=True)
    add_contract.add_argument('--retainer-hours', type=float, required=True)
    add_contract.add_argument('--overflow-rate', type=float, required=True)
    add_contract.add_argument('--start-date', required=True)
    
    add_billing = add_subs.add_parser('billing', help='Add billing details')
    add_billing.add_argument('--routing-number', required=True)
    add_billing.add_argument('--account-number', required=True)
    add_billing.add_argument('--label', help='Optional label (e.g. Primary Checking)')

    # --- MODIFY ---
    parser_modify = subparsers.add_parser('modify', help='Modify an existing record')
    mod_subs = parser_modify.add_subparsers(dest="subcommand", required=True)
    
    mod_company = mod_subs.add_parser('company', help='Modify a company')
    mod_company.add_argument('company_id', type=int)
    mod_company.add_argument('--name')
    mod_company.add_argument('--email')
    mod_company.add_argument('--address')

    mod_contract = mod_subs.add_parser('contract', help='Modify a contract')
    mod_contract.add_argument('contract_id', type=int)
    mod_contract.add_argument('--company-id', type=int)
    mod_contract.add_argument('--client-id', type=int)
    mod_contract.add_argument('--retainer-amount', type=float)
    mod_contract.add_argument('--retainer-hours', type=float)
    mod_contract.add_argument('--overflow-rate', type=float)
    mod_contract.add_argument('--start-date')
    
    mod_billing = mod_subs.add_parser('billing', help='Modify billing details')
    mod_billing.add_argument('billing_id', type=int)
    mod_billing.add_argument('--routing-number')
    mod_billing.add_argument('--account-number')
    mod_billing.add_argument('--label')
    
    mod_work = mod_subs.add_parser('work', help='Modify a work log')
    mod_work.add_argument('work_log_id', type=int)
    mod_work.add_argument('--description')
    mod_work.add_argument('--hours', type=float)
    mod_work.add_argument('--date', type=valid_date)

    # --- LIST ---
    parser_list = subparsers.add_parser('list', help='List records')
    list_subs = parser_list.add_subparsers(dest="subcommand", required=True)
    
    list_company = list_subs.add_parser('company', help='List companies')

    list_contract = list_subs.add_parser('contract', help='List contracts')
    list_contract.add_argument('--active', action='store_true', help='Show only active contracts')

    list_work = list_subs.add_parser('work', help='List work logs')
    list_work.add_argument('--contract-id', type=int, help='Filter by contract ID')
    list_work.add_argument('--month', help='Filter by month (YYYY-MM)')
    list_work.add_argument('--unbilled', action='store_true', help='Show only unbilled work')

    # --- END ---
    parser_end = subparsers.add_parser('end', help='End a contract')
    end_subs = parser_end.add_subparsers(dest="subcommand", required=True)
    
    end_contract = end_subs.add_parser('contract', help='End a contract')
    end_contract.add_argument('contract_id', type=int)
    end_contract.add_argument('--end-date', required=True)

    # --- SET ---
    parser_set = subparsers.add_parser('set', help='Set relationships')
    set_subs = parser_set.add_subparsers(dest="subcommand", required=True)
    
    set_default_billing = set_subs.add_parser('default', help='Set default billing for a contract')
    sdb_subs = set_default_billing.add_subparsers(dest="target", required=True) # just to enforce syntax
    
    sdb_billing = sdb_subs.add_parser('billing')
    sdb_billing.add_argument('contract_id', type=int)
    sdb_billing.add_argument('billing_id', type=int)

    # --- LOG ---
    parser_log = subparsers.add_parser('log', help='Log activities')
    log_subs = parser_log.add_subparsers(dest="subcommand", required=True)
    
    log_work = log_subs.add_parser('work', help='Log work hours')
    log_work.add_argument('contract_id', type=int)
    log_work.add_argument('--description', required=True)
    log_work.add_argument('--hours', type=float, required=True)
    log_work.add_argument('--date', type=valid_date, help='Date worked (YYYY-MM-DD)')

    # --- GENERATE & REGENERATE ---
    parser_gen = subparsers.add_parser('generate', help='Generate documents')
    gen_subs = parser_gen.add_subparsers(dest="subcommand", required=True)
    
    gen_inv = gen_subs.add_parser('invoice', help='Generate an invoice')
    gen_inv.add_argument('contract_id', type=int)
    gen_inv.add_argument('--month', required=True, help='YYYY-MM')
    gen_inv.add_argument('--discount', type=float, default=0.0)
    gen_inv.add_argument('--discount-percent', type=float, default=0.0)
    gen_inv.add_argument('--prepaid', type=float, default=0.0)
    gen_inv.add_argument('--prorated-retainer-amount', type=float)
    gen_inv.add_argument('--prorated-retainer-hours', type=float)
    gen_inv.add_argument('--billing-id', type=int)
    gen_inv.add_argument('--output-dir', default=os.environ.get('INVOICE_OUTPUT_DIR', '.'), help='Output directory for the PDF')
    gen_inv.add_argument('--dry-run', action='store_true')

    parser_regen = subparsers.add_parser('regenerate', help='Regenerate documents')
    regen_subs = parser_regen.add_subparsers(dest="subcommand", required=True)
    
    regen_inv = regen_subs.add_parser('invoice', help='Regenerate an invoice')
    regen_inv.add_argument('invoice_id', type=int)
    regen_inv.add_argument('--discount', type=float, default=0.0)
    regen_inv.add_argument('--discount-percent', type=float, default=0.0)
    regen_inv.add_argument('--prepaid', type=float, default=0.0)
    regen_inv.add_argument('--prorated-retainer-amount', type=float)
    regen_inv.add_argument('--prorated-retainer-hours', type=float)
    regen_inv.add_argument('--billing-id', type=int)
    regen_inv.add_argument('--output-dir', default=os.environ.get('INVOICE_OUTPUT_DIR', '.'), help='Output directory for the PDF')

    # --- MARK ---
    parser_mark = subparsers.add_parser('mark', help='Mark state')
    mark_subs = parser_mark.add_subparsers(dest="subcommand", required=True)
    mark_inv_state = mark_subs.add_parser('invoice', help='Mark invoice state')
    mis_subs = mark_inv_state.add_subparsers(dest="state", required=True)
    
    mark_paid = mis_subs.add_parser('paid')
    mark_paid.add_argument('invoice_id', type=int)

    parsed_args = parser.parse_args(args)
    
    if hasattr(parsed_args, 'discount') and hasattr(parsed_args, 'discount_percent'):
        if parsed_args.discount > 0 and parsed_args.discount_percent > 0:
            parser.error("Cannot provide both --discount and --discount-percent simultaneously.")
            
    return parser, parsed_args
