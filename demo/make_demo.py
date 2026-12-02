"""Erzeugt erfundene Demodaten für Kontor (für Screenshots und zum Ausprobieren).

    python demo/make_demo.py [Ziel.json]

Alle Namen, IBANs und Beträge sind ausgedacht. Die Datei lässt sich in Kontor unter
Konten & Daten → Backup wiederherstellen laden. Gleicher Zufallswert = gleiche Daten.
"""
import json
import random
import sys
from datetime import date, timedelta

START, END = date(2025, 1, 1), date(2026, 11, 30)
rnd = random.Random(42)

# ---------- Institute und Konten ----------

def iban(blz, konto):
    bban = f'{blz}{konto:010d}'
    n = int(bban + '131400')            # D=13, E=14, Prüfziffer 00
    return f'DE{98 - n % 97:02d}{bban}'


def institute(i, name, blz, color, fg='#ffffff', web=''):
    return {'id': i, 'name': name, 'blz': blz, 'bic': '', 'color': color, 'fg': fg, 'logo': '',
            'online': {'method': 'none', 'url': '', 'login': '', 'customer': '', 'tan': '', 'since': ''},
            'contact': {'address': 'Musterstraße 1\n12345 Musterstadt', 'phone': '0800 1234567', 'block': '116 116',
                        'email': '', 'web': web}}


INSTITUTES = {
    'beispielbank': institute('beispielbank', 'Beispielbank', '12345678', '#1f6feb', web='beispielbank.example'),
    'sparkasse': institute('sparkasse', 'Sparkasse Musterstadt', '87654321', '#e2001a', web='sparkasse.example'),
    'brokerage': institute('brokerage', 'Muster Broker', '11223344', '#111111', web='broker.example'),
}


def account(name, typ, inst, konto, opening, desc=''):
    return {'name': name, 'type': typ, 'desc': desc or f'Kontonr. {konto}', 'opening': opening, 'inactive': False,
            'iban': iban(INSTITUTES[inst]['blz'], konto) if typ in ('Bank', 'Oth T', 'CCard') else '',
            'number': str(konto), 'institute': inst, 'locked': True}


ACCOUNTS = {a['name']: a for a in [
    account('Girokonto', 'Bank', 'beispielbank', 4711001, 245000),
    account('Tagesgeld', 'Oth T','beispielbank', 4711002, 800000),
    account('Kreditkarte', 'CCard', 'beispielbank', 4711003, 0),
    account('Gemeinschaftskonto', 'Bank', 'sparkasse', 9900123, 120000),
    account('ETF-Depot', 'Port', 'brokerage', 5550001, 0, 'Depot 5550001'),
    {'name': 'Bargeld', 'type': 'Cash', 'desc': 'Portemonnaie', 'opening': 8000, 'inactive': False,
     'iban': '', 'number': '', 'institute': '', 'locked': True},
]}

# ---------- Kategorien ----------

INCOME = ['Gehalt', 'Gehalt:Weihnachtsgeld', 'Zinsen', 'Erstattungen', 'And. Einkommen']
EXPENSE = ['Wohnen', 'Wohnen:Miete', 'Wohnen:Nebenkosten', 'Strom', 'Internet & Telefon', 'Internet & Telefon:Handy',
           'Lebensmittel', 'Restaurant', 'Auto', 'Auto:Tanken', 'Auto:Werkstatt', 'Auto:Versicherung', 'Auto:Kredit',
           'Versicherung', 'Versicherung:Haftpflicht', 'Versicherung:Hausrat', 'Freizeit', 'Freizeit:Streaming',
           'Freizeit:Sport', 'Freizeit:Kino', 'Kleidung', 'Gesundheit', 'Gesundheit:Apotheke', 'Online-Shopping',
           'Haushalt', 'Geschenke', 'Urlaub', 'Bildung:Bücher', 'Bankgebühren', 'Spenden', 'Frisör', 'Bargeld']
CATEGORIES = {c: {'name': c, 'income': c in INCOME, 'desc': ''} for c in INCOME + EXPENSE}

# ---------- Buchungen ----------

TX, seq = [], [1]


def cents(eur):
    return int(round(eur * 100))


def add(acct, d, amount, payee, category='', memo='', tags=(), transfer=None, sec=None):
    t = {'id': seq[0], 'imp': 'demo', 'key': f'demo|{seq[0]}', 'acct': acct, 'date': d.isoformat(), 'amount': amount,
         'payee': payee, 'memo': memo, 'number': '', 'cleared': 'R' if d < END - timedelta(days=10) else '',
         'category': '' if transfer else category, 'cls': '', 'transfer': transfer, 'splits': [], 'tags': list(tags)}
    if sec:
        t['sec'] = sec
    seq[0] += 1
    TX.append(t)
    return t


def xfer(src, dst, d, amount, payee, memo='', sec=None):
    a = add(src, d, -amount, payee, memo=memo, transfer=dst)
    b = add(dst, d, amount, payee, memo=memo, transfer=src, sec=sec)
    a['link'], b['link'] = b['id'], a['id']
    b['key'] = a['key'] + '|d'


def months():
    y, m = START.year, START.month
    while date(y, m, 1) <= END:
        yield y, m
        m += 1
        if m > 12:
            y, m = y + 1, 1


def day(y, m, d):
    while True:
        try:
            x = date(y, m, d)
            break
        except ValueError:
            d -= 1
    while x.weekday() >= 5:            # Wochenende → nächster Werktag
        x += timedelta(days=1)
    return x if x <= END else None


def jitter(eur, pct):
    return cents(eur * (1 + rnd.uniform(-pct, pct)))


GIRO, TG, KK, GEM, DEPOT, BAR = 'Girokonto', 'Tagesgeld', 'Kreditkarte', 'Gemeinschaftskonto', 'ETF-Depot', 'Bargeld'
MSCI = ('IE00B4L5Y983', 'iShares Core MSCI World UCITS ETF')
EM = ('IE00BKM4GZ66', 'iShares Core MSCI EM IMI UCITS ETF')
PRICE = {MSCI[0]: 88.0, EM[0]: 30.5}

shops = ['Frischmarkt', 'Discount-Markt', 'Bio-Laden Grünkorb', 'Bäckerei Krume', 'Wochenmarkt']
restaurants = ['Pizzeria Da Mario', 'Café Rösterei', 'Burger Werk', 'Sushi Bar Kyo', 'Thai Garden']
online = ['Versandhaus Paketwelt', 'Elektro Blitz Online', 'Buchhandlung Seitenweise']

# Einmalige Ereignisse (vor den Monaten, damit die Kreditkartenabrechnung sie mitnimmt)
for d, acct, eur, payee, cat, memo, tags in [
    (date(2025, 2, 14), KK, 86.40, 'Blumen & Mehr', 'Geschenke', 'Valentinstag', ()),
    (date(2025, 4, 22), GIRO, 412.80, 'Autohaus Zündung', 'Auto:Werkstatt', 'Inspektion', ()),
    (date(2025, 5, 6), GIRO, -128.40, 'Finanzamt Musterstadt', 'Erstattungen', 'Steuererstattung 2024', ()),
    (date(2025, 7, 19), KK, 1240.00, 'Reisebüro Fernweh', 'Urlaub', 'Pauschalreise Kreta', ('Urlaub 2025',)),
    (date(2025, 8, 3), KK, 186.30, 'Taverna Olympos', 'Urlaub', 'Restaurant Kreta', ('Urlaub 2025',)),
    (date(2025, 8, 5), KK, 74.00, 'Mietwagen Insel', 'Urlaub', 'Mietwagen', ('Urlaub 2025',)),
    (date(2025, 11, 30), GIRO, 50.00, 'Kinderhilfe Musterstadt e.V.', 'Spenden', 'Spende', ()),
    (date(2025, 12, 12), KK, 312.50, 'Versandhaus Paketwelt', 'Geschenke', 'Weihnachtsgeschenke', ('Weihnachten',)),
    (date(2025, 12, 18), KK, 95.80, 'Spielwaren Kreisel', 'Geschenke', 'Weihnachtsgeschenke', ('Weihnachten',)),
    (date(2026, 2, 9), GIRO, 189.00, 'Stadtwerke Musterstadt', 'Strom', 'Nachzahlung Jahresabrechnung 2025', ()),
    (date(2026, 3, 27), GIRO, 649.00, 'Elektro Blitz Online', 'Online-Shopping', 'Notebook', ()),
    (date(2026, 5, 12), GIRO, -864.20, 'Finanzamt Musterstadt', 'Erstattungen', 'Steuererstattung 2025', ()),
    (date(2026, 6, 20), KK, 1480.00, 'Ferienhaus Dünenblick', 'Urlaub', 'Ferienhaus Ostsee', ('Urlaub 2026',)),
    (date(2026, 7, 2), KK, 212.40, 'Fischrestaurant Kutter', 'Urlaub', 'Essen Ostsee', ('Urlaub 2026',)),
    (date(2026, 9, 15), GIRO, 365.10, 'Autohaus Zündung', 'Auto:Werkstatt', 'Reifenwechsel und Bremsen', ()),
    (date(2026, 10, 4), GIRO, -120.00, 'Flohmarkt Verkauf', 'And. Einkommen', 'Verkauf altes Fahrrad', ()),
    (date(2026, 11, 30), GIRO, 50.00, 'Kinderhilfe Musterstadt e.V.', 'Spenden', 'Spende', ()),
]:
    add(acct, d, -cents(eur), payee, cat, memo, tags)

for y, m in months():
    first = date(y, m, 1)
    # Einnahmen
    net = 3250.00 if (y, m) < (2026, 4) else 3420.00
    if (d := day(y, m, 28)):
        add(GIRO, d, cents(net), 'Muster Technik GmbH', 'Gehalt', f'Gehalt {m:02d}/{y}')
    if m == 11 and (d := day(y, m, 28)):
        add(GIRO, d, cents(1650 if y == 2025 else 1740), 'Muster Technik GmbH', 'Gehalt:Weihnachtsgeld', 'Weihnachtsgeld')
    # Fixkosten Girokonto
    if (d := day(y, m, 1)):
        add(GIRO, d, -cents(890 if y == 2025 else 915), 'Wohnbau Musterstadt eG', 'Wohnen:Miete', 'Miete Musterweg 5')
        add(GIRO, d, -cents(185), 'Wohnbau Musterstadt eG', 'Wohnen:Nebenkosten', 'Nebenkostenvorauszahlung')
    if (d := day(y, m, 5)):
        add(GIRO, d, -cents(68 if y == 2025 else 74), 'Stadtwerke Musterstadt', 'Strom', 'Abschlag Strom')
    if (d := day(y, m, 8)):
        add(GIRO, d, -cents(39.99), 'Netzfunk Internet', 'Internet & Telefon', 'Glasfaser 500')
        add(GIRO, d, -cents(14.99), 'Mobilfunk Plus', 'Internet & Telefon:Handy', 'Allnet-Tarif')
    if (d := day(y, m, 15)):
        add(GIRO, d, -cents(249.00), 'Autobank Darlehen', 'Auto:Kredit', 'Rate Autokredit 7734')
        add(GIRO, d, -cents(34.90), 'Fitnessstudio Aktiv', 'Freizeit:Sport', 'Mitgliedsbeitrag')
    if m in (1, 7) and (d := day(y, m, 2)):
        add(GIRO, d, -cents(312.40), 'Muster Versicherung AG', 'Auto:Versicherung', 'Kfz-Versicherung Halbjahr')
    if m == 3 and (d := day(y, m, 10)):
        add(GIRO, d, -cents(64.80), 'Muster Versicherung AG', 'Versicherung:Haftpflicht', 'Privathaftpflicht')
        add(GIRO, d, -cents(98.50), 'Muster Versicherung AG', 'Versicherung:Hausrat', 'Hausratversicherung')
    if (d := day(y, m, 3)):
        add(GIRO, d, -cents(4.95), 'Beispielbank', 'Bankgebühren', 'Kontoführung')
    # Sparen
    if (d := day(y, m, 2)):
        xfer(GIRO, TG, d, cents(300), 'Sparrate Tagesgeld', 'Dauerauftrag')
        xfer(GIRO, GEM, d, cents(560), 'Anteil Haushaltskasse', 'Dauerauftrag')
    if (d := day(y, m, 16)):
        for (isin, name), eur in ((MSCI, 200), (EM, 50)):
            PRICE[isin] *= 1 + rnd.gauss(0.012, 0.03)
            price = round(PRICE[isin], 2)
            xfer(GIRO, DEPOT, d, cents(eur), 'Muster Broker', f'Sparplan {name}',
                 sec={'isin': isin, 'name': name, 'shares': round(eur / price, 6), 'price': price})
    # Zinsen
    if (d := day(y, m, 28)):
        add(TG, d, cents(rnd.uniform(14, 22)), 'Beispielbank', 'Zinsen', 'Habenzinsen')
    # Gemeinschaftskonto: Lebensmittel und Haushalt
    for _ in range(rnd.randint(8, 12)):
        d = first + timedelta(days=rnd.randint(0, 27))
        if d <= END:
            add(GEM, d, -jitter(rnd.choice([18, 32, 45, 64, 82]), 0.3), rnd.choice(shops), 'Lebensmittel')
    for _ in range(rnd.randint(1, 3)):
        d = first + timedelta(days=rnd.randint(0, 27))
        if d <= END:
            add(GEM, d, -jitter(28, 0.6), rnd.choice(['Drogerie Glanz', 'Baumarkt Hammer']), 'Haushalt')
    # Kreditkarte: Freizeit und Online
    for _ in range(rnd.randint(2, 5)):
        d = first + timedelta(days=rnd.randint(0, 27))
        if d <= END:
            add(KK, d, -jitter(34, 0.6), rnd.choice(restaurants), 'Restaurant')
    if (d := day(y, m, 12)):
        add(KK, d, -cents(13.99), 'StreamFlix', 'Freizeit:Streaming', 'Abo Standard')
        add(KK, d, -cents(10.99), 'Klangwelt Musik', 'Freizeit:Streaming', 'Musik-Abo')
    for _ in range(rnd.randint(1, 3)):
        d = first + timedelta(days=rnd.randint(0, 27))
        if d <= END:
            shop = rnd.choice(online)
            add(KK, d, -jitter(45, 0.7), shop, 'Bildung:Bücher' if 'Buch' in shop else 'Online-Shopping')
    # Girokonto: Tanken, Bargeld, Sonstiges
    for _ in range(rnd.randint(2, 4)):
        d = first + timedelta(days=rnd.randint(0, 27))
        if d <= END:
            add(GIRO, d, -jitter(62, 0.25), rnd.choice(['Tankstelle Nord', 'Tankstelle am Ring']), 'Auto:Tanken')
    if (d := day(y, m, rnd.randint(5, 20))):
        xfer(GIRO, BAR, d, cents(rnd.choice([80, 100, 150])), 'Geldautomat Beispielbank', 'Barabhebung')
        for _ in range(rnd.randint(5, 9)):
            dd = d + timedelta(days=rnd.randint(0, 12))
            if dd <= END:
                add(BAR, dd, -jitter(16, 0.6), rnd.choice(['Bäckerei Krume', 'Kiosk Eck', 'Wochenmarkt', 'Eisdiele Venezia']),
                    rnd.choice(['Lebensmittel', 'Restaurant', 'Lebensmittel']))
    if rnd.random() < 0.5 and (d := day(y, m, rnd.randint(3, 25))):
        add(GIRO, d, -jitter(32, 0.2), 'Salon Schnittig', 'Frisör')
    if rnd.random() < 0.6 and (d := day(y, m, rnd.randint(3, 25))):
        add(KK, d, -jitter(70, 0.7), rnd.choice(['Modehaus Faden', 'Schuh Schritt']), 'Kleidung')
    if rnd.random() < 0.4 and (d := day(y, m, rnd.randint(3, 25))):
        add(GIRO, d, -jitter(18, 0.6), 'Linden-Apotheke', 'Gesundheit:Apotheke')
    if rnd.random() < 0.25 and (d := day(y, m, rnd.randint(3, 25))):
        add(KK, d, -cents(24.00), 'Kino Lichtspiel', 'Freizeit:Kino')
    # Kreditkartenabrechnung: Vormonat vom Girokonto ausgleichen
    if (d := day(y, m, 20)):
        prev = (date(y, m, 1) - timedelta(days=1)).strftime('%Y-%m')
        due = -sum(t['amount'] for t in TX if t['acct'] == KK and t['date'][:7] == prev and not t['transfer'])
        if due > 0:
            xfer(GIRO, KK, d, due, 'Beispielbank Kreditkarte', f'Abrechnung {prev}')


TX.sort(key=lambda t: (t['date'], t['id']))

# ---------- Regeln, Verträge, Kredit, Kurse ----------

RULES = [{'id': f'r{i}', 'active': True, 'field': 'payee', 'op': 'contains', 'value': v, 'acct': '', 'sign': 'any',
          'min': None, 'max': None, 'category': c, 'tags': [], 'rename': ''}
         for i, (v, c) in enumerate([('Frischmarkt', 'Lebensmittel'), ('Discount-Markt', 'Lebensmittel'),
                                     ('Tankstelle', 'Auto:Tanken'), ('StreamFlix', 'Freizeit:Streaming'),
                                     ('Stadtwerke', 'Strom'), ('Apotheke', 'Gesundheit:Apotheke')], 1)]


def contract(i, name, match, cat, eur, interval, start, term=0, renew=1, notice=1, unit='months', number='', note=''):
    return {'id': f'c{i}', 'name': name, 'match': match, 'category': cat, 'acct': '', 'amount': cents(eur),
            'interval': interval, 'start': start, 'termMonths': term, 'renewMonths': renew, 'noticeValue': notice,
            'noticeUnit': unit, 'remind': 30, 'number': number, 'note': note, 'endedAt': '',
            'contact': f'{match}\nTel. 0800 0000000\nservice@{match.split()[0].lower()}.example'}


CONTRACTS = [
    contract(1, 'Miete', 'Wohnbau Musterstadt eG', 'Wohnen:Miete', 915, 'monthly', '2022-04-01', notice=3, number='WE-0815'),
    contract(2, 'Strom', 'Stadtwerke Musterstadt', 'Strom', 74, 'monthly', '2024-06-01', 12, 1, 1, number='STR-224466'),
    contract(3, 'Glasfaser', 'Netzfunk Internet', 'Internet & Telefon', 39.99, 'monthly', '2024-09-01', 24, 1, 1, number='NF-99812'),
    contract(4, 'Handy', 'Mobilfunk Plus', 'Internet & Telefon:Handy', 14.99, 'monthly', '2025-03-01', 24, 1, 1),
    contract(5, 'Fitnessstudio', 'Fitnessstudio Aktiv', 'Freizeit:Sport', 34.90, 'monthly', '2025-01-01', 12, 1, 4, 'weeks'),
    contract(6, 'StreamFlix', 'StreamFlix', 'Freizeit:Streaming', 13.99, 'monthly', '2023-05-12', 0, 1, 1),
    contract(7, 'Musik-Abo', 'Klangwelt Musik', 'Freizeit:Streaming', 10.99, 'monthly', '2024-02-12', 0, 1, 1),
    contract(8, 'Kfz-Versicherung', 'Muster Versicherung AG', 'Auto:Versicherung', 312.40, 'halfyear', '2023-01-01', 12, 12, 1, number='KFZ-7712'),
    contract(9, 'Privathaftpflicht', 'Muster Versicherung AG', 'Versicherung:Haftpflicht', 64.80, 'yearly', '2021-03-01', 12, 12, 3, number='PH-4410'),
    contract(10, 'Hausrat', 'Muster Versicherung AG', 'Versicherung:Hausrat', 98.50, 'yearly', '2021-03-01', 12, 12, 3, number='HR-4411'),
]

LOANS = [{'id': 'l1', 'name': 'Autokredit', 'kind': 'annuity', 'direction': 'debt', 'lender': 'Autobank',
          'principal': cents(12000), 'start': '2024-03-15', 'rate': 4.9, 'payment': cents(249), 'interval': 'monthly',
          'fixedUntil': '', 'extraPct': 0, 'balance': None, 'balanceDate': '', 'match': 'Autobank Darlehen', 'acct': '',
          'note': 'Kredit für den Gebrauchtwagen', 'extras': []}]

now = '2026-12-01T17:30:00+00:00'
SECURITIES = {isin: {'quote': {'price': round(PRICE[isin] * 1.01, 2), 'currency': 'EUR', 'time': now, 'market': 'Demo'},
                     'fetched': now, 'name': name} for isin, name in (MSCI, EM)}

tags = sorted({g for t in TX for g in t['tags']})
DB = {'version': 1, 'seq': seq[0], 'accounts': ACCOUNTS, 'categories': CATEGORIES, 'classes': [], 'tx': TX,
      'imports': [{'id': 'demo', 'file': 'Demodaten', 'date': now, 'count': len(TX)}], 'institutes': INSTITUTES,
      'tags': tags, 'rules': RULES, 'ruleIgnore': [], 'contracts': CONTRACTS, 'contractIgnore': [], 'loans': LOANS,
      'statements': [], 'csvMaps': {}, 'groups': [], 'securities': SECURITIES,
      'counterpartsV1': True, 'splitFixV2': True, 'trNullV1': True, 'secV1': True}

out = sys.argv[1] if len(sys.argv) > 1 else 'kontor-demo.json'
with open(out, 'w', encoding='utf-8') as f:
    json.dump(DB, f, ensure_ascii=False)
print(f'{out}: {len(TX)} Buchungen, {len(ACCOUNTS)} Konten, {len(CONTRACTS)} Verträge')
