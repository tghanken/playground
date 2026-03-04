import csv

def generate_template(filename: str):
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Description', 'Hours', 'Rate', 'Discount'])
        writer.writerow(['Consulting Services', '10.5', '150.00', '0.00'])
        writer.writerow(['Software Development', '20.0', '150.00', '50.00'])

def load_csv(filename: str) -> list[dict]:
    line_items = []
    with open(filename, mode='r', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            line_items.append(row)
    return line_items
