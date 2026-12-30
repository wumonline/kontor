"""Depotbestand per FinTS (Geschäftsvorfall HKWPD), z. B. ING Direkt-Depot.

Zwei Dinge macht python-fints nicht mit, deshalb steht es hier:
- Depots haben keine IBAN und fehlen darum in der Liste der SEPA-Konten. Sie stehen aber in den Benutzerdaten der Bank (HIUPD).
- Der Bestand kommt als SWIFT-Nachricht MT535. Der Parser der Bibliothek kennt keine Umlaute, keine Anleihen (Nennwert statt
  Stück) und keine Angaben, die über mehrere Zeilen gehen.
Der Bestand ist eine Momentaufnahme, Käufe, Verkäufe und Dividenden stehen nicht darin.
"""
import logging
import re
from datetime import date
from decimal import Decimal, InvalidOperation

ISIN = re.compile(r'[A-Z]{2}[A-Z0-9]{9}\d')
_log = logging.getLogger('fints')
_UMSATZ = {'HKKAZ', 'HKCAZ'}


def _num(s):
    """„1000,5“ oder „N12,“ (negativ) -> Decimal"""
    s = (s or '').strip()
    neg = s.startswith(('N', '-'))
    try:
        v = Decimal(s.lstrip('N-').replace('.', '').replace(',', '.').rstrip('.') or 'x')
    except InvalidOperation:
        return None
    return -v if neg else v


def _day(s):
    try:
        return date(int(s[:4]), int(s[4:6]), int(s[6:8])).isoformat()
    except (ValueError, TypeError):
        return ''


def _fields(text):
    """MT535 in Felder zerlegen: [(':35B:', [Zeile, Folgezeile …])]"""
    out = []
    for line in re.split(r'[\r\n]+|@@', text):   # manche Banken trennen die Zeilen mit @@
        m = re.match(r':(\d\d[A-Z]?):(.*)', line)
        if m:
            out.append((m.group(1), [m.group(2)]))
        elif line.strip() in ('', '-') or line.startswith(('{', '-}')):
            continue
        elif out:
            out[-1][1].append(line)
    return out


def _position(fin):
    """Ein Wertpapier (Block FIN) oder None, wenn ISIN oder Stückzahl fehlen"""
    p = {'isin': '', 'name': '', 'priceDate': ''}
    shares = nominal = price = pct = value = buy = None
    price_cur = value_cur = buy_cur = ''
    for tag, lines in fin:
        head = lines[0]
        if tag == '35B':
            m = re.match(r'ISIN\s*(' + ISIN.pattern + ')', head)
            if m:
                p['isin'] = m.group(1)
            rest = [head[m.end():]] + lines[1:] if m else lines
            name = ''
            for x in rest:
                if x.strip() and not re.match(r'/[A-Z]{2}/', x):   # /DE/ETF110 ist die WKN
                    name += x if len(x) >= 35 else x.rstrip() + ' '    # SWIFT bricht nach 35 Zeichen mitten im Wort um
            p['name'] = re.sub(r'\s+', ' ', name).strip()
        elif tag == '93B' and shares is None and nominal is None:
            m = re.match(r':AGGR//(UNIT|FAMT|AMOR)/(.+)', head)
            if m and m.group(1) == 'UNIT':
                shares = _num(m.group(2))
            elif m:
                nominal = _num(m.group(2))
        elif tag == '90B' and price is None:
            m = re.match(r':MRKT//ACTU/([A-Z]{3})(.+)', head)
            if m:
                price_cur, price = m.group(1), _num(m.group(2))
        elif tag == '90A' and pct is None:
            m = re.match(r':MRKT//PRCT/(.+)', head)
            if m:
                pct = _num(m.group(1))
        elif tag in ('98A', '98C') and head.startswith(':PRIC//'):
            p['priceDate'] = _day(head[7:])
        elif tag == '19A' and value is None:
            m = re.match(r':HOLD//(N?)([A-Z]{3})(.+)', head)
            if m:
                value_cur, value = m.group(2), _num(m.group(1) + m.group(3))
        elif tag == '70E' and head.startswith(':HOLD//'):
            # Zeile 1: Lagerung und Art, Zeile 2: Einstandskurs+Währung+Datum
            for x in [head[7:]] + lines[1:]:
                m = re.match(r'2([\d.]*,?\d+|\d+,)\+(EUR|[A-Z]{3}|%)?', x)
                if m and buy is None:
                    buy, buy_cur = _num(m.group(1)), m.group(2) or ''
    n = shares if shares is not None else nominal
    if not p['isin'] or n is None:
        return None
    if value_cur and value_cur != 'EUR':
        value = None
    if value is None and price is not None and price_cur == 'EUR' and shares is not None:
        value = shares * price
    if value is None and nominal is not None and pct is not None and not value_cur:
        value = nominal * pct / 100
    # Kurs je Stück in Euro. Bei Fremdwährung und Anleihen (Prozent vom Nennwert) aus dem Kurswert gerechnet
    if shares is None or price_cur != 'EUR':
        price = value / n if value is not None and n else None
    cost = None
    if buy is not None and shares is not None and buy_cur == 'EUR':
        cost = shares * buy
    elif buy is not None and nominal is not None and buy_cur in ('%', 'EUR', ''):
        # Einstand in Prozent. Nur wenn der Nennwert in Euro ist: dann passt Nennwert x Kurs ungefähr zum Kurswert
        if pct is not None and value and abs(nominal * pct / 100 / value - 1) < Decimal('0.03'):
            cost = nominal * buy / 100
    p.update(shares=n, value=value, price=price, cost=cost)
    return p


def parse(text):
    """MT535 -> {'date', 'pos': [{isin, name, shares, price, priceDate, value, cost}], 'skipped'}; value und cost in Cent.
    skipped: Positionen, die sich nicht lesen ließen. Dann darf die App nichts ausbuchen, was in der Liste fehlt."""
    fin, stat, prep, found, skipped = None, '', '', {}, 0
    for tag, lines in _fields(text):
        head = lines[0].strip()
        if tag == '16R' and head == 'FIN':
            if fin is not None:
                skipped += 1
            fin = []
        elif tag == '16S' and head == 'FIN':
            p = _position(fin or [])
            fin = None
            if p is None:
                skipped += 1
                continue
            q = found.get(p['isin'])
            if q is None:
                found[p['isin']] = p
                continue
            # Dasselbe Wertpapier in mehreren Teilbeständen (z. B. gesperrt und frei): zusammenzählen
            q['shares'] += p['shares']
            for k in ('value', 'cost'):
                q[k] = q[k] + p[k] if q[k] is not None and p[k] is not None else None
        elif fin is not None:
            fin.append((tag, lines))
        elif tag in ('98A', '98C'):
            m = re.match(r':(STAT|PREP)//(\d{8})', head)
            if m and m.group(1) == 'STAT':
                stat = stat or _day(m.group(2))
            elif m:
                prep = prep or _day(m.group(2))
    if fin is not None:
        skipped += 1   # Nachricht bricht mitten in einer Position ab

    def cent(v):
        return int((v * 100).to_integral_value()) if v is not None else None
    today = date.today().isoformat()
    day = stat or prep or today
    return {'date': min(day, today), 'skipped': skipped,
            'pos': [dict(p, shares=float(p['shares']), price=float(p['price']) if p['price'] is not None else None,
                         value=cent(p['value']), cost=cent(p['cost'])) for p in found.values()]}


def _norm(v):
    return re.sub(r'\W', '', str(v or '')).lstrip('0')


def find(client, known=()):
    """Depots des Zugangs: [{'number', 'sub', 'blz', 'name', 'guess'}]. known: Depotnummern aus Kontor. Nennt die Bank gar kein
    Depot, werden sie trotzdem versucht (guess), ein Fehler dabei zählt nicht. umsatz: Unter der Nummer gibt es auch
    ein Konto mit Umsätzen, das normal abgerufen werden muss."""
    if not client.bpd.find_segment_first('HIWPDS'):
        return []   # Bank bietet keinen Depotbestand an
    known = {_norm(k): str(k) for k in known if _norm(k)}
    out, others, kinds = [], set(), []
    for upd in client.upd.find_segments('HIUPD'):
        info = getattr(upd, 'account_information', None)
        number = str(getattr(info, 'account_number', None) or '')
        if not number:
            continue
        ops = {str(t.transaction) for t in getattr(upd, 'allowed_transactions', None) or [] if getattr(t, 'transaction', None)}
        try:
            kind = int(getattr(upd, 'account_type', None) or 0)
        except (TypeError, ValueError):
            kind = 0
        typed = 30 <= kind <= 39 or 60 <= kind <= 69   # Wertpapier- und Fondsdepots
        allowed = 'HKWPD' in ops
        kinds.append(f'{kind}{"+HKWPD" if allowed else ""}')
        if (typed and (allowed or not ops)) or (allowed and not ops & _UMSATZ):
            bank = getattr(info, 'bank_identifier', None)
            out.append({'number': number, 'sub': getattr(info, 'subaccount_number', None) or None,
                        'blz': str(getattr(bank, 'bank_code', None) or client.bank_identifier.bank_code),
                        'name': str(getattr(upd, 'account_product_name', None) or ''), 'guess': False})
        if ops & _UMSATZ:
            others.add(_norm(number))
    for k, number in known.items() if not out else ():
        if k not in others:
            out.append({'number': re.sub(r'\W', '', number), 'sub': None, 'blz': str(client.bank_identifier.bank_code), 'name': '', 'guess': True})
    for d in out:
        d['umsatz'] = d['guess'] or _norm(d['number']) in others
    _log.info('FinTS: Kontoarten laut Bank %s, Depots %d', ', '.join(kinds) or 'keine', len(out))
    return out


def _text(responses):
    parts = []
    for r in responses:
        h = getattr(r, 'holdings', b'')
        if isinstance(h, (bytes, bytearray)):
            try:
                h = bytes(h).decode('utf-8')
            except UnicodeDecodeError:
                h = bytes(h).decode('iso-8859-1')
        parts.append(str(h or ''))
    return '\n'.join(parts)


def request(client, depot):
    """wie FinTS3Client.get_holdings, liefert aber den Text der Bank (oder NeedTANResponse)"""
    from fints.models import SEPAAccount
    from fints.segments.depot import HKWPD5, HKWPD6
    # Das BIC braucht python-fints hier nur für das Land
    acc = SEPAAccount(iban=None, bic='XXXXDEXXXXX', accountnumber=depot['number'], subaccount=depot['sub'], blz=depot['blz'])
    with client._get_dialog() as dialog:
        cmd = client._find_highest_supported_command(HKWPD5, HKWPD6)
        return client._fetch_with_touchdowns(
            dialog,
            lambda touchdown: cmd(account=cmd._fields['account'].type.from_sepa_account(acc), touchdown_point=touchdown),
            _text,
            'HIWPD',
        )
