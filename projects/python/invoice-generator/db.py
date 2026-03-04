import sqlite3

def get_connection(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def setup_db(db_path: str):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS billing_info (
        id INTEGER PRIMARY KEY,
        label TEXT,
        routing_number TEXT NOT NULL,
        account_number TEXT NOT NULL
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT,
        address TEXT
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS contracts (
        id INTEGER PRIMARY KEY,
        company_id INTEGER NOT NULL,
        client_id INTEGER NOT NULL,
        retainer_amount REAL NOT NULL,
        retainer_hours REAL NOT NULL,
        overflow_rate REAL NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT,
        default_billing_id INTEGER,
        next_invoice_sequence INTEGER DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (company_id) REFERENCES companies(id),
        FOREIGN KEY (client_id) REFERENCES companies(id),
        FOREIGN KEY (default_billing_id) REFERENCES billing_info(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY,
        contract_id INTEGER NOT NULL,
        billing_id INTEGER NOT NULL,
        invoice_month TEXT NOT NULL,
        invoice_number TEXT NOT NULL,
        subtotal REAL NOT NULL,
        discount_amount REAL DEFAULT 0,
        discount_percent REAL DEFAULT 0,
        prepaid_credit REAL DEFAULT 0,
        grand_total REAL NOT NULL,
        status TEXT NOT NULL DEFAULT 'PENDING',
        prorated_retainer_amount REAL,
        prorated_retainer_hours REAL,
        generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (billing_id) REFERENCES billing_info(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS invoice_line_items (
        id INTEGER PRIMARY KEY,
        invoice_id INTEGER NOT NULL,
        date TEXT,
        description TEXT NOT NULL,
        hours REAL NOT NULL,
        rate REAL NOT NULL,
        amount REAL NOT NULL,
        is_retainer BOOLEAN DEFAULT 0,
        FOREIGN KEY (invoice_id) REFERENCES invoices(id)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS work_logs (
        id INTEGER PRIMARY KEY,
        contract_id INTEGER NOT NULL,
        description TEXT NOT NULL,
        hours REAL NOT NULL,
        date_worked TEXT NOT NULL,
        invoice_id INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (contract_id) REFERENCES contracts(id),
        FOREIGN KEY (invoice_id) REFERENCES invoices(id)
    )
    ''')
    
    conn.commit()
    conn.close()

def add_company(db_path, name, email=None, address=None):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO companies (name, email, address) 
    VALUES (?, ?, ?)
    ''', (name, email, address))
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id

def modify_company(db_path, company_id, **kwargs):
    if not kwargs:
        return
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    fields = []
    values = []
    for k, v in kwargs.items():
        fields.append(f"{k} = ?")
        values.append(v)
        
    values.append(company_id)
    query = f"UPDATE companies SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def list_companies(db_path):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM companies")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_company(db_path, company_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM companies WHERE id = ?', (company_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def add_contract(db_path, company_id, client_id, retainer_amount, retainer_hours, overflow_rate, start_date):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO contracts 
    (company_id, client_id, retainer_amount, retainer_hours, overflow_rate, start_date) 
    VALUES (?, ?, ?, ?, ?, ?)
    ''', (company_id, client_id, retainer_amount, retainer_hours, overflow_rate, start_date))
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id

def get_contract(db_path, contract_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    SELECT c.*, 
           comp.name as company_name, comp.address as company_address, comp.email as company_email,
           cli.name as client_name, cli.address as client_address, cli.email as client_email
    FROM contracts c
    JOIN companies comp ON c.company_id = comp.id
    JOIN companies cli ON c.client_id = cli.id
    WHERE c.id = ?''', (contract_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def modify_contract(db_path, contract_id, **kwargs):
    if not kwargs:
        return
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    fields = []
    values = []
    for k, v in kwargs.items():
        fields.append(f"{k} = ?")
        values.append(v)
    
    values.append(contract_id)
    
    query = f"UPDATE contracts SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def list_contracts(db_path, active_only=False):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    if active_only:
        cursor.execute('''
        SELECT c.*, 
               comp.name as company_name, 
               cli.name as client_name
        FROM contracts c
        JOIN companies comp ON c.company_id = comp.id
        JOIN companies cli ON c.client_id = cli.id
        WHERE c.end_date IS NULL OR c.end_date > date('now')
        ''')
    else:
        cursor.execute('''
        SELECT c.*, 
               comp.name as company_name, 
               cli.name as client_name
        FROM contracts c
        JOIN companies comp ON c.company_id = comp.id
        JOIN companies cli ON c.client_id = cli.id
        ''')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def end_contract(db_path, contract_id, end_date):
    modify_contract(db_path, contract_id, end_date=end_date)

def add_billing(db_path, routing_number, account_number, label=None):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO billing_info (routing_number, account_number, label) 
    VALUES (?, ?, ?)
    ''', (routing_number, account_number, label))
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id

def get_billing(db_path, billing_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM billing_info WHERE id = ?', (billing_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def modify_billing(db_path, billing_id, **kwargs):
    if not kwargs:
        return
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    fields = []
    values = []
    for k, v in kwargs.items():
        fields.append(f"{k} = ?")
        values.append(v)
        
    values.append(billing_id)
    query = f"UPDATE billing_info SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def set_default_billing(db_path, contract_id, billing_id):
    modify_contract(db_path, contract_id, default_billing_id=billing_id)

def log_work(db_path, contract_id, description, hours, date_worked):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO work_logs (contract_id, description, hours, date_worked)
    VALUES (?, ?, ?, ?)
    ''', (contract_id, description, hours, date_worked))
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id

def modify_work(db_path, work_log_id, **kwargs):
    if not kwargs:
        return
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    fields = []
    values = []
    for k, v in kwargs.items():
        fields.append(f"{k} = ?")
        values.append(v)
        
    values.append(work_log_id)
    query = f"UPDATE work_logs SET {', '.join(fields)} WHERE id = ?"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

def get_unbilled_work(db_path, contract_id, month):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    SELECT * FROM work_logs 
    WHERE contract_id = ? 
    AND invoice_id IS NULL 
    AND date_worked LIKE ?
    ORDER BY date_worked ASC
    ''', (contract_id, f"{month}-%"))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def list_work_logs(db_path, contract_id=None, month=None, unbilled_only=False):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    query = '''
    SELECT w.*, c.id as contract_id, comp.name as company_name, cli.name as client_name
    FROM work_logs w
    JOIN contracts c ON w.contract_id = c.id
    JOIN companies comp ON c.company_id = comp.id
    JOIN companies cli ON c.client_id = cli.id
    WHERE 1=1
    '''
    params = []
    
    if contract_id:
        query += " AND w.contract_id = ?"
        params.append(contract_id)
    
    if month:
        query += " AND w.date_worked LIKE ?"
        params.append(f"{month}-%")
        
    if unbilled_only:
        query += " AND w.invoice_id IS NULL"
        
    query += " ORDER BY w.date_worked DESC, w.id DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_latest_invoice_sequence(db_path, contract_id):
    contract = get_contract(db_path, contract_id)
    return contract['next_invoice_sequence'] if contract else 1

def increment_invoice_sequence(db_path, contract_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('UPDATE contracts SET next_invoice_sequence = next_invoice_sequence + 1 WHERE id = ?', (contract_id,))
    conn.commit()
    conn.close()

def get_invoice(db_path, contract_id, month):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM invoices WHERE contract_id = ? AND invoice_month = ?', (contract_id, month))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_invoice_by_id(db_path, invoice_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute('''
    SELECT i.*, 
           comp.name as company_name, comp.address as company_address, comp.email as company_email,
           cli.name as client_name, cli.address as client_address, cli.email as client_email,
           b.label as billing_label, b.routing_number as billing_routing, b.account_number as billing_account
    FROM invoices i
    JOIN contracts c ON i.contract_id = c.id
    JOIN companies comp ON c.company_id = comp.id
    JOIN companies cli ON c.client_id = cli.id
    JOIN billing_info b ON i.billing_id = b.id
    WHERE i.id = ?''', (invoice_id,))
    invoice_row = cursor.fetchone()
    
    if not invoice_row:
        conn.close()
        return None
        
    invoice = dict(invoice_row)
    
    # Nest billing info to match generate_invoice_data output
    invoice['billing_info'] = {
        'label': invoice.pop('billing_label'),
        'routing_number': invoice.pop('billing_routing'),
        'account_number': invoice.pop('billing_account')
    }
    
    cursor.execute('SELECT * FROM invoice_line_items WHERE invoice_id = ?', (invoice_id,))
    items = cursor.fetchall()
    invoice['line_items'] = [dict(i) for i in items]
    
    conn.close()
    return invoice

def mark_invoice_paid(db_path, invoice_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("UPDATE invoices SET status = 'PAID' WHERE id = ?", (invoice_id,))
    conn.commit()
    conn.close()

def delete_invoice(db_path, invoice_id):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    # Release work logs
    cursor.execute('UPDATE work_logs SET invoice_id = NULL WHERE invoice_id = ?', (invoice_id,))
    # Delete items
    cursor.execute('DELETE FROM invoice_line_items WHERE invoice_id = ?', (invoice_id,))
    # Delete invoice
    cursor.execute('DELETE FROM invoices WHERE id = ?', (invoice_id,))
    conn.commit()
    conn.close()

def create_invoice(db_path, invoice_data, work_log_ids):
    conn = get_connection(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
    INSERT INTO invoices 
    (contract_id, billing_id, invoice_month, invoice_number, subtotal, discount_amount, discount_percent, prepaid_credit, grand_total, prorated_retainer_amount, prorated_retainer_hours)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        invoice_data['contract_id'],
        invoice_data['billing_id'],
        invoice_data['invoice_month'],
        invoice_data['invoice_number'],
        invoice_data['subtotal'],
        invoice_data.get('discount_amount', 0),
        invoice_data.get('discount_percent', 0),
        invoice_data.get('prepaid_credit', 0),
        invoice_data['grand_total'],
        invoice_data.get('prorated_retainer_amount'),
        invoice_data.get('prorated_retainer_hours')
    ))
    
    invoice_id = cursor.lastrowid
    
    for item in invoice_data['line_items']:
        cursor.execute('''
        INSERT INTO invoice_line_items (invoice_id, date, description, hours, rate, amount, is_retainer)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (invoice_id, item.get('date'), item['description'], item['hours'], item['rate'], item['amount'], item.get('is_retainer', False)))
        
    for w_id in work_log_ids:
        cursor.execute('UPDATE work_logs SET invoice_id = ? WHERE id = ?', (invoice_id, w_id))
        
    conn.commit()
    conn.close()
    return invoice_id
