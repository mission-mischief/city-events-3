"""
Clean city_events.csv — filter noise before output.
Drops: meetings, cancellations, board governance terms.
"""

import csv
import re

INPUT  = 'city_events.csv'
OUTPUT = 'city_events_clean.csv'

DROP = re.compile(
    r'\bmeeting\b'
    r'|\bcancell?ed\b'
    r'|\bboard of\b'
    r'|\badvisory board\b'
    r'|\bzoning board\b'
    r'|\bplanning board\b'
    r'|\bboard of trustees\b',
    re.IGNORECASE
)

with open(INPUT, newline='', encoding='utf-8') as fin, \
     open(OUTPUT, 'w', newline='', encoding='utf-8') as fout:
    reader = csv.DictReader(fin)
    writer = csv.DictWriter(fout, fieldnames=reader.fieldnames)
    writer.writeheader()
    total = kept = 0
    for row in reader:
        total += 1
        if not DROP.search(row['name']):
            writer.writerow(row)
            kept += 1

print(f"Input: {total:,}  Dropped: {total-kept:,}  Output: {kept:,} -> {OUTPUT}")
