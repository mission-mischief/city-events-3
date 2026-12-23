"""
Phase 3 — Scrape city calendar pages for free community events
Extracts: name, startDate, endDate, location, url
Methods: microdata (itemprop) → ld+json fallback
"""

import csv
import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

INPUT     = 'sitemap_urls_events.csv'
OUTPUT    = 'city_events.csv'
NO_SIGNAL = 'city_events_no_signal.csv'
TIMEOUT   = 12
DELAY     = 0.5

HEADERS = {'User-Agent': 'Mozilla/5.0 (compatible; MissionMischief-Crawler/1.0; +https://missionmischief.online)'}

OUTPUT_FIELDS = ['GEOID', 'MUNICIPALITY', 'STATE', 'page_url', 'name', 'startDate', 'endDate', 'location', 'event_url', 'method']
NO_SIG_FIELDS = ['GEOID', 'MUNICIPALITY', 'STATE', 'page_url', 'status']

def extract_microdata(soup, page_url):
    events = []
    for start in soup.find_all(itemprop='startDate'):
        node = start
        name = loc = end_el = link = None
        for _ in range(8):
            node = node.parent
            if node is None:
                break
            if not name:
                name = node.find(itemprop='name')
            if not loc:
                loc = node.find(itemprop='location') or node.find(itemprop='address')
            if not end_el:
                end_el = node.find(itemprop='endDate')
            if not link:
                link = node.find('a', href=True)
            if name:
                break
        if not name:
            continue
        href = link['href'] if link else ''
        if href and not href.startswith('http'):
            href = urljoin(page_url, href)
        events.append({
            'name':      name.get_text(strip=True),
            'startDate': start.get('datetime') or start.get_text(strip=True),
            'endDate':   (end_el.get('datetime') or end_el.get_text(strip=True)) if end_el else '',
            'location':  loc.get_text(separator=' ', strip=True) if loc else '',
            'event_url': href,
            'method':    'microdata',
        })
    return events

def extract_ldjson(soup, page_url):
    events = []
    for tag in soup.find_all('script', type='application/ld+json'):
        try:
            data = json.loads(tag.string)
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get('@type') == 'WebPage':
                    items = item.get('@graph', [])
                for it in (items if isinstance(items, list) else [item]):
                    if not isinstance(it, dict):
                        continue
                    if it.get('@type') not in ('Event', 'SocialEvent', 'Festival', 'MusicEvent', 'TheaterEvent', 'EducationEvent'):
                        continue
                    loc = it.get('location', {})
                    if isinstance(loc, list):
                        loc = loc[0] if loc else {}
                    loc_name = loc.get('name', '') if isinstance(loc, dict) else ''
                    addr = loc.get('address', '') if isinstance(loc, dict) else ''
                    if isinstance(addr, dict):
                        addr = ', '.join(filter(None, [addr.get('streetAddress'), addr.get('addressLocality'), addr.get('addressRegion')]))
                    events.append({
                        'name':      it.get('name', '').strip(),
                        'startDate': it.get('startDate', ''),
                        'endDate':   it.get('endDate', ''),
                        'location':  f"{loc_name} {addr}".strip(),
                        'event_url': it.get('url', it.get('@id', '')),
                        'method':    'ld+json',
                    })
        except Exception:
            continue
    return events

def already_done(filepath):
    done = set()
    try:
        with open(filepath, newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done.add(row['GEOID'])
    except FileNotFoundError:
        pass
    return done

def main():
    seen_geo = set()
    rows = []
    with open(INPUT, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if '/calendar' in row['page_url'].lower() and row['GEOID'] not in seen_geo:
                seen_geo.add(row['GEOID'])
                rows.append(row)

    print(f"{len(rows)} cities with /calendar URLs")

    done = already_done(OUTPUT) | already_done(NO_SIGNAL)
    events_new   = len(already_done(OUTPUT)) > 0
    nosignal_new = len(already_done(NO_SIGNAL)) > 0

    events_f   = open(OUTPUT,    'a', newline='', encoding='utf-8')
    nosignal_f = open(NO_SIGNAL, 'a', newline='', encoding='utf-8')
    events_w   = csv.DictWriter(events_f,   fieldnames=OUTPUT_FIELDS)
    nosignal_w = csv.DictWriter(nosignal_f, fieldnames=NO_SIG_FIELDS)

    if not events_new:
        events_w.writeheader()
    if not nosignal_new:
        nosignal_w.writeheader()

    total_events = total_nosig = 0

    for i, row in enumerate(rows):
        if row['GEOID'] in done:
            continue

        url = row['page_url']
        if url and not url.startswith('http'):
            url = 'https://' + url

        print(f"[{i+1}/{len(rows)}] {row['MUNICIPALITY']}, {row['STATE']}")

        try:
            r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
            if r.status_code != 200:
                nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': f'HTTP {r.status_code}'})
                nosignal_f.flush()
                total_nosig += 1
                time.sleep(DELAY)
                continue

            soup   = BeautifulSoup(r.text, 'html.parser')
            events = extract_microdata(soup, url) or extract_ldjson(soup, url)

            if events:
                for e in events:
                    events_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, **e})
                events_f.flush()
                print(f"  ✓ {len(events)} events ({events[0]['method']})")
                total_events += len(events)
            else:
                nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': 'no_signal'})
                nosignal_f.flush()
                print(f"  — no signal")
                total_nosig += 1

        except Exception as e:
            nosignal_w.writerow({'GEOID': row['GEOID'], 'MUNICIPALITY': row['MUNICIPALITY'], 'STATE': row['STATE'], 'page_url': url, 'status': f'error: {e}'})
            nosignal_f.flush()
            print(f"  ERROR: {e}")
            total_nosig += 1

        time.sleep(DELAY)

    events_f.close()
    nosignal_f.close()
    print(f"\nDone. {total_events} events, {total_nosig} no-signal. -> {OUTPUT}")

if __name__ == '__main__':
    main()
