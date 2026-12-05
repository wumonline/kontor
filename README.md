# Kontor

Persönliche Finanzverwaltung für den eigenen Server (Unraid/Docker): Konten, Buchungen, Kategorien und Regeln,
Verträge und Abos, Kredite, Depot mit aktuellen Kursen. Die Daten bleiben auf dem eigenen Server.

## Funktionen

- **Import:** Quicken (QIF), CSV vieler Banken mit Duplikaterkennung und Saldoabgleich, Trade Republic (Cash-Konto und Depot getrennt), PayPal (eigenes Konto mit Händlern, Aufladungen werden mit der Abbuchung im Girokonto verknüpft)
- **Online-Abruf per FinTS/HBCI** mit TAN-Freigabe (pushTAN, photoTAN, chipTAN manuell). Die PIN kann auf Wunsch gespeichert werden, verschlüsselt (AES-256-GCM) mit einem Schlüssel aus dem Kontor-Passwort, nie im Klartext. In der Übersicht ruft „Jetzt abrufen“ alle Banken nacheinander ab und zeigt, wann zuletzt abgerufen wurde.
- **Profile** für getrennte Haushalte (z. B. die Konten der Eltern): Umschalten per Symbol oben, je Profil eigene Daten, Sicherungen, FinTS-Zugänge und Eingangsordner, auf Wunsch mit eigenem Passwort
- **Bargeld und Kassenbuch:** schnelle Erfassung auch am Handy, Kassenbuch mit laufendem Bestand, Abhebungen am Automaten per Regel als Umbuchung ins Bargeld
- **Umbuchungen** zwischen eigenen Konten, automatisch verknüpft und abgeglichen
- **Belege an Buchungen** (Rechnungen, Fotos): im Buchungsdialog oder beim Hochladen mit Vorschlägen aus dem Dateinamen
- **Sparen und Tilgung** getrennt von den Ausgaben: Umbuchungen auf Spar-, Depot- und Rentenkonten zählen als Sparen, Kreditraten als Tilgung plus Zinsen
- **Kategorien, Tags und Regeln** für die automatische Zuordnung, auch als Umbuchung auf ein Konto; Tags für viele Buchungen auf einmal per Mehrfachauswahl
- **Kontogruppen** nach Kontoart oder selbst angelegt, mit Summen und als Buchungsfilter
- **Sparkonten** mit Zinssatz-Verlauf und Zinshochrechnung, **Rentenkonten** mit Auszahlungstermin, Prognose zum Auszahlungstag, Fondsguthaben und Umbuchung der Beiträge aus Sammelabbuchungen
- **Geldfluss** als Sankey-Diagramm: Einnahmen → Konten → Ausgaben
- **Übersicht** mit Einnahmen/Ausgaben pro Monat und Ausgaben nach Kategorie
- **Einstellungen** für Schriftgröße, Hell/Dunkel und Farbschema (pro Browser)
- **Verträge und Abos** mit Kündigungsfristen, Erkennung aus wiederkehrenden Zahlungen
- **Kredite** mit Tilgungsplan und Sondertilgung
- **Depot** mit Positionen, Einstand, aktuellem Kurs (über onvista, es wird nur die ISIN übertragen) und Gewinn/Verlust
- **Drucken und CSV-Export** der Listen und Auswertungen
- **Backup** als JSON, stündliche, tägliche und Sicherungen vor jedem Update auf dem Server

## Aufbau

| Pfad | Inhalt |
|---|---|
| `app/index.html` | die komplette App (HTML/JS, ohne externe Abhängigkeiten) |
| `server/` | Python-Server: liefert die App aus, speichert die Daten, FinTS-Abruf, Kurse |
| `Dockerfile`, `docker-compose.yml`, `unraid/` | Container und Unraid-Vorlage |
| `docs/` | Planung |

Die App läuft auch ohne Server direkt im Browser (`app/index.html` öffnen); die Daten liegen dann nur in diesem Browser.

## Installation auf Unraid

Siehe [UNRAID.md](UNRAID.md).

## Lokal starten

```bash
pip install -r server/requirements.txt
HOST=127.0.0.1 PORT=8091 DATA_DIR=./data python server/app.py
```

Dann `http://localhost:8091` öffnen.

## Demodaten

Zum Ausprobieren liegt in [demo/kontor-demo.json](demo/kontor-demo.json) ein erfundener Haushalt: sechs Konten,
rund 1.200 Buchungen von Januar 2025 bis November 2026, ETF-Sparplan, Verträge und ein Autokredit.
In Kontor unter **Konten & Daten → Backup wiederherstellen** laden. Das ersetzt alle vorhandenen Daten, also nur in
einer leeren Instanz (z. B. mit eigenem `DATA_DIR`). `python demo/make_demo.py` erzeugt die Datei neu.

## Datenschutz

Keine Telemetrie, keine externen Skripte oder Schriften. Nach außen gehen nur der FinTS-Abruf zur eigenen Bank
und die ISINs der Depotpositionen für die Kursabfrage.
