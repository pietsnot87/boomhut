"""Alle migraties, op volgorde (besluit D1).

Regels:
- Een migratie krijgt een volgnummer en een naam: "001_basis".
- Een bestaande migratie pas je NOOIT aan. Wijzigen = een nieuwe migratie onderaan.
- Datacorrecties zijn ook migraties.
- Migraties die een tabel opnieuw opbouwen, zet je in ZONDER_FK (foreign keys tijdelijk uit).
"""

MIGRATIES: list[tuple[str, str]] = [
    ("001_basis", """
        -- instellingen bestaat al (db.migreer maakt hem aan); hier de rest van de basis.
        CREATE TABLE nieuws (
            id INTEGER PRIMARY KEY,
            datum TEXT NOT NULL,              -- JJJJ-MM-DD
            titel TEXT NOT NULL,
            tekst TEXT NOT NULL DEFAULT ''
        );
        INSERT INTO nieuws (datum, titel, tekst) VALUES
            ('2026-11-04', 'De basis staat', 'Kop en menu, stijlgids, meldingen en de terugknop werken.');
    """),
    ("002_voorbeeld", """
        -- Voorbeeldonderdeel om de basis te laten zien. Bij een nieuwe app vervang je dit.
        CREATE TABLE voorbeelden (
            id INTEGER PRIMARY KEY,
            titel TEXT NOT NULL,
            notitie TEXT NOT NULL DEFAULT '',
            aangemaakt TEXT NOT NULL
        );
        INSERT INTO voorbeelden (titel, notitie, aangemaakt) VALUES
            ('Eerste voorbeeld', 'Een regel in een lijst, met een detailpagina.', '2026-11-04T12:00:00+01:00'),
            ('Tweede voorbeeld', '', '2026-11-04T12:05:00+01:00');
    """),
    ("003_gebruikers", """
        -- Gebruikers en inloggen (besluiten G1–G8).
        CREATE TABLE gebruikers (
            id INTEGER PRIMARY KEY,
            naam TEXT NOT NULL,
            inlognaam TEXT NOT NULL UNIQUE COLLATE NOCASE,
            wachtwoord_hash TEXT,                       -- leeg tot de uitnodiging is gebruikt
            rol TEXT NOT NULL DEFAULT 'lid',
            actief INTEGER NOT NULL DEFAULT 1,          -- 0 = geblokkeerd (nooit verwijderen)
            sessie_versie INTEGER NOT NULL DEFAULT 1,   -- ophogen = overal uitgelogd (G4)
            thema TEXT,                                 -- weergave per gebruiker (K6)
            tekstgrootte TEXT,
            aangemaakt TEXT NOT NULL,
            laatst_ingelogd TEXT
        );
        -- Uitnodigings- en herstellinks: alleen een sha256-hash, één per persoon (G3).
        CREATE TABLE links (
            token_hash TEXT PRIMARY KEY,
            gebruiker_id INTEGER NOT NULL UNIQUE REFERENCES gebruikers(id),
            verloopt TEXT NOT NULL
        );
        -- Rem op wachtwoorden raden (G5).
        CREATE TABLE inlogpogingen (
            inlognaam TEXT NOT NULL COLLATE NOCASE,
            adres TEXT NOT NULL,
            wanneer TEXT NOT NULL
        );
        CREATE INDEX inlogpogingen_wanneer ON inlogpogingen (wanneer);
        -- Activiteitenlog (V1).
        CREATE TABLE activiteit (
            id INTEGER PRIMARY KEY,
            wanneer TEXT NOT NULL,
            gebruiker_id INTEGER REFERENCES gebruikers(id),
            actie TEXT NOT NULL,
            soort TEXT,                                 -- waar het over gaat (zie prullenbak.SOORTEN)
            ding_id INTEGER,
            details TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX activiteit_wanneer ON activiteit (wanneer);
    """),
    ("004_zacht_verwijderen", """
        -- Zacht verwijderen (D2): verwijderd = tijdstip, leeg = gewoon zichtbaar.
        ALTER TABLE voorbeelden ADD COLUMN verwijderd TEXT;
        ALTER TABLE voorbeelden ADD COLUMN verwijderd_door INTEGER REFERENCES gebruikers(id);
    """),
    ("005_versies_en_nieuws", """
        -- Versiegeschiedenis (vinkje D3): bij elke wijziging de oude tekst bewaren. De tabel bestaat altijd;
        -- of hij gevuld wordt, hangt af van het vinkje.
        CREATE TABLE versies (
            id INTEGER PRIMARY KEY,
            soort TEXT NOT NULL,
            ding_id INTEGER NOT NULL,
            inhoud TEXT NOT NULL,             -- JSON met de velden zoals ze waren
            wanneer TEXT NOT NULL,
            door INTEGER REFERENCES gebruikers(id)
        );
        CREATE INDEX versies_ding ON versies (soort, ding_id);
        -- Nieuws: tot welke datum heeft iemand het gezien (stip bij ⓘ, K2).
        ALTER TABLE gebruikers ADD COLUMN nieuws_gezien TEXT;
        ALTER TABLE nieuws ADD COLUMN door INTEGER REFERENCES gebruikers(id);
    """),
    ("006_nieuws_uit_bestand", """
        -- Wat is er nieuw vanzelf (0.35.0): berichten uit app/nieuws.md krijgen een sleutel (datum + titel).
        -- Berichten die een beheerder zelf schrijft, houden een lege sleutel (SQLite staat meerdere NULL's toe).
        ALTER TABLE nieuws ADD COLUMN sleutel TEXT;
        CREATE UNIQUE INDEX nieuws_sleutel ON nieuws (sleutel);
    """),
    # --- Boomhut (vanaf hier eigen migraties; 001–006 komen uit Henk Basis 0.38.0) ---
    ("007_boomhut_start", """
        -- Het voorbeeldonderdeel van de basis is weg; Boomhut heeft het niet nodig.
        DROP TABLE voorbeelden;
        -- De berichten van de basis horen niet bij Boomhut; die van Boomhut komen uit app/nieuws.md.
        DELETE FROM nieuws;
        -- Elke bewoner heeft een gebruikersnaam (wat anderen zien) en een blaadje als plaatje.
        ALTER TABLE gebruikers ADD COLUMN gebruikersnaam TEXT;
        -- blaadje: sleutel uit boom.BLAADJES
        ALTER TABLE gebruikers ADD COLUMN blaadje TEXT;
        CREATE UNIQUE INDEX gebruikers_gebruikersnaam ON gebruikers (gebruikersnaam COLLATE NOCASE);
    """),
    ("007_plaatjescode", """
        -- Inloggen met plaatjes en ouderbevestiging (basis 0.39.0, vinkje PLAATJESCODE).
        ALTER TABLE gebruikers ADD COLUMN inlogsoort TEXT NOT NULL DEFAULT 'wachtwoord';
        ALTER TABLE gebruikers ADD COLUMN goedkeuren TEXT NOT NULL DEFAULT 'elke_dag';
        ALTER TABLE gebruikers ADD COLUMN plaatjes_hash TEXT;
        ALTER TABLE gebruikers ADD COLUMN plaatjes_sinds TEXT;
        ALTER TABLE gebruikers ADD COLUMN plaatjes_fout INTEGER NOT NULL DEFAULT 0;
        ALTER TABLE gebruikers ADD COLUMN plaatjes_slot TEXT;
        -- Welke ouders keuren goed voor welk kind (leeg = elke beheerder).
        CREATE TABLE toezicht (
            kind_id INTEGER NOT NULL REFERENCES gebruikers(id),
            ouder_id INTEGER NOT NULL REFERENCES gebruikers(id),
            PRIMARY KEY (kind_id, ouder_id)
        );
        -- Apparaten waarop iemand met plaatjes inlogde: alleen een hash van het kenmerk in de cookie.
        CREATE TABLE apparaten (
            gebruiker_id INTEGER NOT NULL REFERENCES gebruikers(id),
            kenmerk_hash TEXT NOT NULL,
            naam TEXT NOT NULL DEFAULT '',
            eerst TEXT NOT NULL,
            laatst TEXT NOT NULL,
            goedgekeurd_op TEXT,
            onthouden INTEGER NOT NULL DEFAULT 1,       -- 0 na "Ik ben … niet"
            PRIMARY KEY (gebruiker_id, kenmerk_hash)
        );
        CREATE TABLE inlogverzoeken (
            id INTEGER PRIMARY KEY,
            gebruiker_id INTEGER NOT NULL REFERENCES gebruikers(id),
            token_hash TEXT NOT NULL UNIQUE,
            kenmerk_hash TEXT NOT NULL,
            apparaat_naam TEXT NOT NULL DEFAULT '',
            adres TEXT NOT NULL DEFAULT '',
            bekend INTEGER NOT NULL DEFAULT 0,
            nieuwe_hash TEXT,
            status TEXT NOT NULL,
            aangemaakt TEXT NOT NULL,
            beslist_op TEXT,
            beslist_door INTEGER REFERENCES gebruikers(id)
        );
        CREATE INDEX inlogverzoeken_status ON inlogverzoeken (status, aangemaakt);
    """),
]

ZONDER_FK: set[str] = set()
