# Consulting Contract Manager & Invoice Generator

This Python-based command-line interface (CLI) application helps manage consulting contracts, track billable hours, and generate professional PDF invoices. It uses a SQLite database backend and integrates seamlessly with Nix.

---

## Getting Started

### Running via Nix
If you are using Nix, you can run the application directly from the flake:
```bash
nix run .#invoice-generator -- [command] [args...]
```

### Running via Python / uv
Ensure you have the required dependencies installed (see `invoice.py` script metadata: `fpdf2`, `pytest`, `python-dateutil`):
```bash
# Using uv (recommended)
uv run projects/python/invoice-generator/invoice.py [command] [args...]

# Or setting PYTHONPATH and using python
export PYTHONPATH=projects/python/invoice-generator
python projects/python/invoice-generator/invoice.py [command] [args...]
```

---

## Configuration

You can configure the behavior of the application using command-line flags or environment variables:

| Setting | CLI Option | Environment Variable | Default Value | Description |
|---|---|---|---|---|
| **Database Path** | `--db <path>` | `CONTRACTS_DB_PATH` | `contracts.db` | Path to the SQLite database file. |
| **Output Directory** | `--output-dir <path>` | `INVOICE_OUTPUT_DIR` | `.` | Target directory where generated invoice PDFs are saved. |

---

## Core Invoicing Logic

The tool automatically applies billing rules when generating invoices:
1. **Retainer Fee**: A base fee (defined in the contract) is charged, which includes a set number of retainer hours.
2. **Hour Allocation**: All unbilled work logs matching the specified month are retrieved. Their hours are subtracted from the contract's remaining retainer hours.
3. **Overflow Hours**: Any hours logged beyond the included retainer hours are billed at the contract's `overflow_rate`.
4. **Discounts**: Flat discounts (`--discount`) or percentage discounts (`--discount-percent`) can be applied (they are mutually exclusive) to the subtotal minus any prepaid credits.
5. **Prepaid Credit**: A prepaid credit amount (`--prepaid`) can be subtracted from the total.
6. **Persistence**:
   - In standard mode, the generated invoice is saved to the SQLite database, and the relevant work logs are associated with the new invoice ID so they cannot be double-billed. The contract's invoice sequence is incremented.
   - In dry-run mode (`--dry-run`), calculations are done and the PDF is generated, but no database changes are saved.

---

## Command Reference

### Global Flags
* `--db <path>`: Specifies a custom SQLite database file.

### 1. Adding Records (`add`)
Add new entities to the database.

* **Add Company**
  ```bash
  invoice-generator add company --name <name> [--email <email>] [--address <address>]
  ```
* **Add Contract**
  ```bash
  invoice-generator add contract --company-id <id> --client-id <id> --retainer-amount <amount> --retainer-hours <hours> --overflow-rate <rate> --start-date <YYYY-MM-DD>
  ```
* **Add Billing Details** (Bank account details printed on invoices)
  ```bash
  invoice-generator add billing --routing-number <routing> --account-number <account> [--label <label>]
  ```

### 2. Modifying Records (`modify`)
Update existing records by their IDs. Only the specified flags will be modified.

* **Modify Company**
  ```bash
  invoice-generator modify company <company_id> [--name <name>] [--email <email>] [--address <address>]
  ```
* **Modify Contract**
  ```bash
  invoice-generator modify contract <contract_id> [--company-id <id>] [--client-id <id>] [--retainer-amount <amount>] [--retainer-hours <hours>] [--overflow-rate <rate>] [--start-date <date>]
  ```
* **Modify Billing Details**
  ```bash
  invoice-generator modify billing <billing_id> [--routing-number <routing>] [--account-number <account>] [--label <label>]
  ```
* **Modify Work Log**
  ```bash
  invoice-generator modify work <work_log_id> [--description <desc>] [--hours <hours>] [--date <YYYY-MM-DD>]
  ```

### 3. Listing Records (`list`)
View database records.

* **List Companies**
  ```bash
  invoice-generator list company
  ```
* **List Contracts**
  ```bash
  invoice-generator list contract [--active]
  ```
* **List Work Logs**
  ```bash
  invoice-generator list work [--contract-id <id>] [--month <YYYY-MM>] [--unbilled]
  ```

### 4. Relationship Setup (`set`)
* **Set Default Billing for Contract** (Associates bank details with a contract)
  ```bash
  invoice-generator set default billing <contract_id> <billing_id>
  ```

### 5. Logging Work (`log`)
* **Log Work Hours**
  ```bash
  invoice-generator log work <contract_id> --description <desc> --hours <hours> [--date <YYYY-MM-DD>]
  ```
  *(If `--date` is omitted, the current date is used.)*

### 6. Ending Contracts (`end`)
* **End Contract** (Sets the end date for a contract)
  ```bash
  invoice-generator end contract <contract_id> --end-date <YYYY-MM-DD>
  ```

### 7. Document Generation (`generate` / `regenerate`)
* **Generate Invoice** (Finds unbilled work for the month, calculates totals, creates database entries, and builds a PDF)
  ```bash
  invoice-generator generate invoice <contract_id> --month <YYYY-MM> [--discount <amount> | --discount-percent <percent>] [--prepaid <amount>] [--prorated-retainer-amount <amount>] [--prorated-retainer-hours <hours>] [--billing-id <id>] [--output-dir <path>] [--dry-run]
  ```
* **Regenerate Invoice** (Deletes an existing invoice, releases its work logs, and generates a new invoice using the original invoice number and sequence)
  ```bash
  invoice-generator regenerate invoice <invoice_id> [--discount <amount> | --discount-percent <percent>] [--prepaid <amount>] [--prorated-retainer-amount <amount>] [--prorated-retainer-hours <hours>] [--billing-id <id>] [--output-dir <path>]
  ```

### 8. Mark Invoice Paid (`mark`)
* **Mark Invoice Paid** (Changes status to `PAID`)
  ```bash
  invoice-generator mark invoice paid <invoice_id>
  ```

---

## Step-by-Step Example Workflow

Here is how to set up and run the system end-to-end:

### 1. Add Companies
Create companies for the service provider (you) and the client:
```bash
nix run .#invoice-generator -- add company --name "Acme Consulting Ltd" --email "billing@acme.com" --address "123 Main St, Tech City"
# Company added successfully with ID: 1

nix run .#invoice-generator -- add company --name "SafeSpace Global Corp" --email "finance@safespace.com" --address "456 Safety Way, Safe Haven"
# Company added successfully with ID: 2
```

### 2. Create a Contract
Establish a contract between the companies. We'll set a monthly retainer of **$2,000.00** including **10 hours** of work. Any additional hours are billed at an overflow rate of **$150.00/hour**:
```bash
nix run .#invoice-generator -- add contract --company-id 1 --client-id 2 --retainer-amount 2000 --retainer-hours 10 --overflow-rate 150 --start-date 2026-06-01
# Contract added successfully with ID: 1
```

### 3. Add Billing Info and Link to Contract
Add your payment routing details and link them to the contract:
```bash
nix run .#invoice-generator -- add billing --routing-number "123456789" --account-number "987654321" --label "Acme Checking"
# Billing added successfully with ID: 1

nix run .#invoice-generator -- set default billing 1 1
# Default billing for contract 1 set to billing 1.
```

### 4. Log Hours
Log work performed during June 2026:
```bash
nix run .#invoice-generator -- log work 1 --description "Initial infrastructure review" --hours 6 --date 2026-06-05
nix run .#invoice-generator -- log work 1 --description "Vulnerability scanning configuration" --hours 6 --date 2026-06-12
```

### 5. Check Logged Hours
Check the unbilled logs:
```bash
nix run .#invoice-generator -- list work --contract-id 1 --month 2026-06 --unbilled
```
This will print a summary table:
```
ID   Date         Client               Hours  Invoiced?  Description
--------------------------------------------------------------------------------
2    2026-06-12   SafeSpace Global... 6.0    NO         Vulnerability scanning configuration
1    2026-06-05   SafeSpace Global... 6.0    NO         Initial infrastructure review
```
Total hours worked: 12 (10 hours covered by the retainer, plus 2 hours overflow).

### 6. Generate the Invoice
First, do a dry run to inspect the invoice name and path:
```bash
nix run .#invoice-generator -- generate invoice 1 --month 2026-06 --dry-run
# [DRY RUN] Generated invoice saved to ./INV-SSGC-001.pdf
```

Run the actual invoice generation to commit it to the database:
```bash
nix run .#invoice-generator -- generate invoice 1 --month 2026-06
# Generated invoice saved to ./INV-SSGC-001.pdf
```
*The PDF is created, and the work logs are now marked as invoiced under `INV-SSGC-001`.*

---

## Running Tests

### Via Nix
You can run automated tests using Nix:
```bash
nix flake check
```

### Via pytest
If running locally in a Python environment:
```bash
pytest projects/python/invoice-generator/tests
```
