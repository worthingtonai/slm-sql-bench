-- Minimal seed database for slm-sql-bench tests
-- This is NOT the full Chinook schema.
-- It only provides a small set of tables sufficient for tests.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS artists;
DROP TABLE IF EXISTS albums;
DROP TABLE IF EXISTS tracks;
DROP TABLE IF EXISTS Invoice;

CREATE TABLE artists (
    ArtistId INTEGER PRIMARY KEY,
    Name TEXT NOT NULL
);

CREATE TABLE albums (
    AlbumId INTEGER PRIMARY KEY,
    Title TEXT NOT NULL,
    ArtistId INTEGER NOT NULL,
    FOREIGN KEY (ArtistId) REFERENCES artists (ArtistId)
);

CREATE TABLE tracks (
    TrackId INTEGER PRIMARY KEY,
    Name TEXT NOT NULL,
    AlbumId INTEGER NOT NULL,
    Milliseconds INTEGER,
    UnitPrice REAL,
    FOREIGN KEY (AlbumId) REFERENCES albums (AlbumId)
);

CREATE TABLE Invoice (
    InvoiceId INTEGER PRIMARY KEY,
    BillingCountry TEXT NOT NULL,
    Total REAL NOT NULL
);

INSERT INTO artists (ArtistId, Name) VALUES
(1, 'AC/DC'),
(2, 'Accept'),
(3, 'Aerosmith');

INSERT INTO albums (AlbumId, Title, ArtistId) VALUES
(1, 'High Voltage', 1),
(2, 'Balls to the Wall', 2),
(3, 'Get a Grip', 3);

INSERT INTO tracks (TrackId, Name, AlbumId, Milliseconds, UnitPrice) VALUES
(1, 'T.N.T.', 1, 210000, 0.99),
(2, 'Balls to the Wall', 2, 342000, 0.99),
(3, 'Crazy', 3, 300000, 0.99),
(4, 'Walk This Way', 3, 210000, 0.99);

INSERT INTO Invoice (InvoiceId, BillingCountry, Total) VALUES
(1, 'USA', 10.00),
(2, 'USA', 5.50),
(3, 'Switzerland', 42.00),
(4, 'Germany', 12.30),
(5, 'Germany', 7.70);