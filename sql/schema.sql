-- Patent Intelligence Database Schema
-- Generated: 2026-04-27
-- Database: patents_data.db

CREATE TABLE companies (
                company_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

CREATE TABLE inventors (
                inventor_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                country TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

CREATE TABLE patent_companies (
                patent_id TEXT,
                company_id TEXT,
                PRIMARY KEY (patent_id, company_id),
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                FOREIGN KEY (company_id) REFERENCES companies(company_id)
            );

CREATE TABLE patent_inventors (
                patent_id TEXT,
                inventor_id TEXT,
                PRIMARY KEY (patent_id, inventor_id),
                FOREIGN KEY (patent_id) REFERENCES patents(patent_id),
                FOREIGN KEY (inventor_id) REFERENCES inventors(inventor_id)
            );

CREATE TABLE patents (
                patent_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                abstract TEXT,
                filing_date DATE,
                year INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

-- Performance Indexes
CREATE INDEX IF NOT EXISTS idx_patent_inventors_patent_id ON patent_inventors(patent_id);
CREATE INDEX IF NOT EXISTS idx_patent_inventors_inventor_id ON patent_inventors(inventor_id);
CREATE INDEX IF NOT EXISTS idx_patent_companies_patent_id ON patent_companies(patent_id);
CREATE INDEX IF NOT EXISTS idx_patent_companies_company_id ON patent_companies(company_id);
CREATE INDEX IF NOT EXISTS idx_inventors_country ON inventors(country);
CREATE INDEX IF NOT EXISTS idx_patents_year ON patents(year);

