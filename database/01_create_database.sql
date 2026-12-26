-- =============================================================
-- Zara Intelligence — Script 01: Create Database
-- =============================================================
-- Run as: mysql -u root -p < database/01_create_database.sql
--
-- DISCLAIMER: All data in this database is entirely synthetic.
-- It does not represent actual Zara India business performance.
-- =============================================================

DROP DATABASE IF EXISTS zara_intelligence;

CREATE DATABASE zara_intelligence
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE zara_intelligence;

SELECT 'Database zara_intelligence created successfully.' AS status;
