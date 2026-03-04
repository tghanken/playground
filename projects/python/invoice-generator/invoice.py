# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "fpdf2",
#     "pytest",
#     "python-dateutil",
# ]
# ///

import sys
from datetime import datetime
from cli import parse_args
from db import setup_db, add_contract, modify_contract, list_contracts, end_contract, \
    add_billing, modify_billing, set_default_billing, log_work, modify_work, list_work_logs, mark_invoice_paid, \
    add_company, modify_company, list_companies
from billing_logic import generate_invoice_data, regenerate_invoice_data
from pdf_gen import generate_pdf

def main():
    parser, args = parse_args()

    # Always ensure DB is set up
    setup_db(args.db)

    # Dispatch logic based on command and subcommand
    cmd = args.command
    
    if cmd == 'add':
        if args.subcommand == 'company':
            cid = add_company(args.db, args.name, args.email, args.address)
            print(f"Company added successfully with ID: {cid}")
        elif args.subcommand == 'contract':
            cid = add_contract(args.db, args.company_id, args.client_id, args.retainer_amount, args.retainer_hours, args.overflow_rate, args.start_date)
            print(f"Contract added successfully with ID: {cid}")
        elif args.subcommand == 'billing':
            bid = add_billing(args.db, args.routing_number, args.account_number, args.label)
            print(f"Billing added successfully with ID: {bid}")

    elif cmd == 'modify':
        if args.subcommand == 'company':
            kwargs = {k: v for k, v in vars(args).items() if k not in ['command', 'subcommand', 'company_id', 'db'] and v is not None}
            modify_company(args.db, args.company_id, **kwargs)
            print(f"Company {args.company_id} modified successfully.")
        elif args.subcommand == 'contract':
            # Extract only kwargs that were provided
            kwargs = {k: v for k, v in vars(args).items() if k not in ['command', 'subcommand', 'contract_id', 'db'] and v is not None}
            modify_contract(args.db, args.contract_id, **kwargs)
            print(f"Contract {args.contract_id} modified successfully.")
        elif args.subcommand == 'billing':
            kwargs = {k: v for k, v in vars(args).items() if k not in ['command', 'subcommand', 'billing_id', 'db'] and v is not None}
            modify_billing(args.db, args.billing_id, **kwargs)
            print(f"Billing {args.billing_id} modified successfully.")
        elif args.subcommand == 'work':
            kwargs = {k: v for k, v in vars(args).items() if k not in ['command', 'subcommand', 'work_log_id', 'db'] and v is not None}
            modify_work(args.db, args.work_log_id, **kwargs)
            print(f"Work log {args.work_log_id} modified successfully.")

    elif cmd == 'list':
        if args.subcommand == 'company':
            companies = list_companies(args.db)
            for c in companies:
                print(f"[{c['id']}] {c['name']} (Email: {c['email'] or 'N/A'}, Address: {c['address'] or 'N/A'})")
        elif args.subcommand == 'contract':
            contracts = list_contracts(args.db, active_only=args.active)
            for c in contracts:
                stat = "Active" if not c['end_date'] or c['end_date'] > datetime.now().strftime('%Y-%m-%d') else "Ended"
                print(f"[{c['id']}] {c['company_name']} -> {c['client_name']} ({stat})")
        elif args.subcommand == 'work':
            logs = list_work_logs(args.db, contract_id=args.contract_id, month=args.month, unbilled_only=args.unbilled)
            if not logs:
                print("No work logs found matching criteria.")
            else:
                print(f"{'ID':<4} {'Date':<12} {'Client':<20} {'Hours':<6} {'Invoiced?':<10} {'Description'}")
                print("-" * 80)
                for l in logs:
                    bill_status = f"INV-{l['invoice_id']}" if l['invoice_id'] else "NO"
                    print(f"{l['id']:<4} {l['date_worked']:<12} {l['client_name']:<20} {l['hours']:<6.1f} {bill_status:<10} {l['description']}")

    elif cmd == 'end':
        if args.subcommand == 'contract':
            end_contract(args.db, args.contract_id, args.end_date)
            print(f"Contract {args.contract_id} ended on {args.end_date}.")

    elif cmd == 'set':
        if getattr(args, 'target', None) == 'billing':
            set_default_billing(args.db, args.contract_id, args.billing_id)
            print(f"Default billing for contract {args.contract_id} set to billing {args.billing_id}.")

    elif cmd == 'log':
        if args.subcommand == 'work':
            date_worked = args.date or datetime.now().strftime('%Y-%m-%d')
            wid = log_work(args.db, args.contract_id, args.description, args.hours, date_worked)
            print(f"Work logged successfully with ID: {wid}")

    elif cmd == 'generate':
        if args.subcommand == 'invoice':
            try:
                data = generate_invoice_data(
                    args.db, args.contract_id, args.month, 
                    discount=args.discount, discount_percent=args.discount_percent, 
                    prepaid=args.prepaid, prorated_retainer_amount=args.prorated_retainer_amount, 
                    prorated_retainer_hours=args.prorated_retainer_hours,
                    billing_id=args.billing_id, dry_run=args.dry_run
                )
                output = generate_pdf(data, output_dir=args.output_dir)
                print(f"{'[DRY RUN] ' if args.dry_run else ''}Generated invoice saved to {output}")
            except Exception as e:
                print(f"Error generating invoice: {e}")
                sys.exit(1)

    elif cmd == 'regenerate':
        if args.subcommand == 'invoice':
            try:
                data = regenerate_invoice_data(
                    args.db, args.invoice_id, 
                    discount=args.discount, discount_percent=args.discount_percent, 
                    prepaid=args.prepaid, prorated_retainer_amount=args.prorated_retainer_amount, 
                    prorated_retainer_hours=args.prorated_retainer_hours,
                    billing_id=args.billing_id
                )
                output = generate_pdf(data, output_dir=args.output_dir)
                print(f"Regenerated invoice saved to {output}")
            except Exception as e:
                print(f"Error regenerating invoice: {e}")
                sys.exit(1)

    elif cmd == 'mark':
        if args.state == 'paid':
            mark_invoice_paid(args.db, args.invoice_id)
            print(f"Invoice {args.invoice_id} marked as paid.")

if __name__ == "__main__":
    main()
