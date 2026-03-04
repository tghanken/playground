from db import get_unbilled_work, get_contract, get_latest_invoice_sequence, increment_invoice_sequence, get_invoice, create_invoice, delete_invoice, get_invoice_by_id, get_billing
import calendar

def derive_service_period(month, contract_start, contract_end=None):
    """Derives service period based on month and contract dates."""
    year, m = map(int, month.split('-'))
    last_day = calendar.monthrange(year, m)[1]
    month_start = f"{month}-01"
    month_end = f"{month}-{last_day:02d}"
    
    period_start = max(month_start, contract_start)
    if contract_end:
        period_end = min(month_end, contract_end)
    else:
        period_end = month_end
        
    return period_start, period_end

def generate_invoice_data(
    db_path, 
    contract_id, 
    month, 
    discount=0.0, 
    discount_percent=0.0, 
    prepaid=0.0, 
    prorated_retainer_amount=None, 
    prorated_retainer_hours=None,
    billing_id=None,
    dry_run=True,
    is_regenerate=False,
    invoice_number=None,
    skip_sequence_increment=False
):
    """
    Implements the billing rules and creates an invoice record.
    Returns the invoice data dictionary.
    """
    if discount > 0 and discount_percent > 0:
        raise ValueError("Cannot provide both discount and discount_percent.")
        
    contract = get_contract(db_path, contract_id)
    if not contract:
        raise ValueError(f"Contract {contract_id} not found.")
        
    actual_billing_id = billing_id or contract['default_billing_id']
    if not actual_billing_id:
        raise ValueError("No billing ID provided and contract has no default billing configured.")
        
    billing_info = get_billing(db_path, actual_billing_id)
    if not billing_info:
        raise ValueError(f"Billing info {actual_billing_id} not found.")

    if not is_regenerate:
        existing = get_invoice(db_path, contract_id, month)
        if existing:
            # Duplicate check from spec
            data = get_invoice_by_id(db_path, existing['id'])
            # Derive period for cached data
            p_start, p_end = derive_service_period(month, contract['start_date'], contract['end_date'])
            data['period_start'] = p_start
            data['period_end'] = p_end
            return data
            
    # Step 1: Retainer identification
    ret_amount = prorated_retainer_amount if prorated_retainer_amount is not None else contract['retainer_amount']
    ret_hours = prorated_retainer_hours if prorated_retainer_hours is not None else contract['retainer_hours']
    
    if invoice_number:
        inv_number = invoice_number
    else:
        seq = get_latest_invoice_sequence(db_path, contract_id)
        client_init = "".join(w[0] for w in contract['client_name'].split()).upper()
        inv_number = f"INV-{client_init}-{seq:03d}"

    period_start, period_end = derive_service_period(month, contract['start_date'], contract['end_date'])

    # Step 2: Unbilled Work
    work_logs = get_unbilled_work(db_path, contract_id, month)
    
    # Structure we'll return
    snapshot = {
        'contract_id': contract_id,
        'billing_id': actual_billing_id,
        'invoice_month': month,
        'invoice_number': inv_number,
        'company_name': contract['company_name'],
        'company_email': contract.get('company_email'),
        'company_address': contract.get('company_address'),
        'client_name': contract['client_name'],
        'client_email': contract.get('client_email'),
        'client_address': contract.get('client_address'),
        'billing_info': {
            'label': billing_info.get('label'),
            'routing_number': billing_info.get('routing_number'),
            'account_number': billing_info.get('account_number')
        },
        'line_items': [],
        'prorated_retainer_amount': prorated_retainer_amount,
        'prorated_retainer_hours': prorated_retainer_hours,
        'period_start': period_start,
        'period_end': period_end
    }
    
    # Step 3: Retainer Line Item
    is_prorated = prorated_retainer_amount is not None or prorated_retainer_hours is not None
    desc_prefix = "Prorated Retainer Fee" if is_prorated else "Retainer Fee"
    
    snapshot['line_items'].append({
        'date': None,
        'description': f"{desc_prefix} ({ret_hours} hours included)",
        'hours': ret_hours,
        'rate': 0.0,
        'amount': ret_amount,
        'is_retainer': True
    })
    
    # Step 4 & 5: Calculate Deductions and Overages
    remaining_retainer_hours = ret_hours
    sum_overage = 0.0
    processed_work_ids = []
    
    for log in work_logs:
        processed_work_ids.append(log['id'])
        h = log['hours']
        desc = log['description']
        date = log['date_worked']
        
        if remaining_retainer_hours >= h:
            # Totally covered
            remaining_retainer_hours -= h
            snapshot['line_items'].append({
                'date': date,
                'description': f"[Covered by Retainer] {desc}",
                'hours': h,
                'rate': 0.0,
                'amount': 0.0,
                'is_retainer': False
            })
        elif remaining_retainer_hours > 0:
            # Partially covered
            covered = remaining_retainer_hours
            overflow = h - covered
            remaining_retainer_hours = 0
            
            # Covered part
            snapshot['line_items'].append({
                'date': date,
                'description': f"[Covered by Retainer] {desc}",
                'hours': covered,
                'rate': 0.0,
                'amount': 0.0,
                'is_retainer': False
            })
            
            # Overflow part
            ov_amount = overflow * contract['overflow_rate']
            sum_overage += ov_amount
            snapshot['line_items'].append({
                'date': date,
                'description': desc,
                'hours': overflow,
                'rate': contract['overflow_rate'],
                'amount': ov_amount,
                'is_retainer': False
            })
        else:
            # Completely overage
            ov_amount = h * contract['overflow_rate']
            sum_overage += ov_amount
            snapshot['line_items'].append({
                'date': date,
                'description': desc,
                'hours': h,
                'rate': contract['overflow_rate'],
                'amount': ov_amount,
                'is_retainer': False
            })

    # Step 6: Discounts
    subtotal = ret_amount + sum_overage
    snapshot['subtotal'] = subtotal
    snapshot['prepaid_credit'] = prepaid
    
    base_for_discount = subtotal - prepaid
    calc_disc_amount = 0.0
    
    if discount_percent > 0:
        calc_disc_amount = base_for_discount * (discount_percent / 100.0)
        snapshot['discount_percent'] = discount_percent
        snapshot['discount_amount'] = calc_disc_amount
    else:
        calc_disc_amount = discount
        snapshot['discount_amount'] = discount
        snapshot['discount_percent'] = 0.0
        
    grand = max(0.0, base_for_discount - calc_disc_amount)
    snapshot['grand_total'] = grand
    
    # Step 7: Persistence
    if not dry_run:
        invoice_id = create_invoice(db_path, snapshot, processed_work_ids)
        if not skip_sequence_increment and not invoice_number:
            increment_invoice_sequence(db_path, contract_id)
        snapshot['id'] = invoice_id
        return snapshot
        
    return snapshot

def regenerate_invoice_data(db_path, invoice_id, discount=0.0, discount_percent=0.0, prepaid=0.0, prorated_retainer_amount=None, prorated_retainer_hours=None, billing_id=None, dry_run=False):
    old_inv = get_invoice_by_id(db_path, invoice_id)
    if not old_inv:
        raise ValueError(f"Invoice {invoice_id} not found.")
        
    contract_id = old_inv['contract_id']
    month = old_inv['invoice_month']
    
    if not dry_run:
        delete_invoice(db_path, invoice_id)
        
    # We call generate with is_regenerate=True to bypass the dup check
    return generate_invoice_data(
        db_path,
        contract_id,
        month,
        discount=discount,
        discount_percent=discount_percent,
        prepaid=prepaid,
        prorated_retainer_amount=prorated_retainer_amount,
        prorated_retainer_hours=prorated_retainer_hours,
        billing_id=billing_id or old_inv['billing_id'],
        dry_run=dry_run,
        is_regenerate=True,
        invoice_number=old_inv['invoice_number'],
        skip_sequence_increment=True
    )
