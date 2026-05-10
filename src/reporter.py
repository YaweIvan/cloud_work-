"""
Reporter Module
Generates CSV, JSON, and console reports
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime


class Reporter:
    """Generate analysis reports in multiple formats"""
    
    def __init__(self, analysis_results, output_dir):
        self.results = analysis_results
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_all_reports(self):
        """Generate all report formats with progress tracking"""
        import sys
        import time
        
        print("\n--- Generating Reports ---")
        start_time = time.time()
        
        # CSV Reports
        sys.stdout.write("[1/3] Generating CSV reports... ")
        sys.stdout.flush()
        csv_start = time.time()
        self.generate_csv_reports()
        csv_time = time.time() - csv_start
        print(f"✓ ({csv_time:.2f}s)")
        
        # JSON Report
        sys.stdout.write("[2/3] Generating JSON report... ")
        sys.stdout.flush()
        json_start = time.time()
        self.generate_json_report()
        json_time = time.time() - json_start
        print(f"✓ ({json_time:.2f}s)")
        
        # Console Report
        sys.stdout.write("[3/3] Generating console report... ")
        sys.stdout.flush()
        console_start = time.time()
        self.generate_console_report()
        console_time = time.time() - console_start
        print(f"✓ ({console_time:.2f}s)")
        
        total_time = time.time() - start_time
        print(f"\n[✓] All reports completed in {total_time:.2f}s!")
    
    def generate_csv_reports(self):
        """Generate individual CSV reports"""
        
        # Top Inventors
        if 'q1_top_inventors' in self.results:
            df = self._result_to_dataframe(self.results['q1_top_inventors'])
            df.to_csv(self.output_dir / 'top_inventors.csv', index=False)
        
        # Top Companies
        if 'q2_top_companies' in self.results:
            df = self._result_to_dataframe(self.results['q2_top_companies'])
            df.to_csv(self.output_dir / 'top_companies.csv', index=False)
        
        # Country Trends
        if 'q3_top_countries' in self.results:
            df = self._result_to_dataframe(self.results['q3_top_countries'])
            df.to_csv(self.output_dir / 'country_trends.csv', index=False)
        
        # Time Trends
        if 'q4_trends_over_time' in self.results:
            df = self._result_to_dataframe(self.results['q4_trends_over_time'])
            df.to_csv(self.output_dir / 'patent_trends_by_year.csv', index=False)
        
        # Ranking
        if 'q7_ranking_query' in self.results:
            df = self._result_to_dataframe(self.results['q7_ranking_query'])
            df.to_csv(self.output_dir / 'inventor_rankings.csv', index=False)
    
    def generate_json_report(self):
        """Generate comprehensive JSON report matching dashboard display"""
        total_patents = 0
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = self.results['q4_trends_over_time']['data']
            pc_idx = cols.index('patent_count')
            total_patents = sum(row[pc_idx] for row in data)

        report = {
            'metadata': {
                'generated': datetime.now().isoformat(),
                'total_patents': total_patents,
                'total_inventors': 0,
                'total_companies': 0
            },
            'top_50_inventors': [],
            'top_50_companies': [],
            'top_20_countries': [],
            'patent_trends': [],
            'summary': {}
        }

        # Top 50 Inventors
        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            inventor_data = self.results['q1_top_inventors']['data']
            report['metadata']['total_inventors'] = len(inventor_data)
            
            for idx, row in enumerate(inventor_data[:50], 1):
                d = dict(zip(cols, row))
                report['top_50_inventors'].append({
                    'rank': idx,
                    'name': d.get('name'),
                    'patent_count': d.get('patent_count'),
                    'location': d.get('country', 'Unknown')
                })

        # Top 50 Companies
        if 'q2_top_companies' in self.results:
            cols = self.results['q2_top_companies']['columns']
            company_data = self.results['q2_top_companies']['data']
            report['metadata']['total_companies'] = len(company_data)
            
            for idx, row in enumerate(company_data[:50], 1):
                d = dict(zip(cols, row))
                report['top_50_companies'].append({
                    'rank': idx,
                    'name': d.get('name'),
                    'patent_count': d.get('patent_count')
                })

        # Top 20 Countries with percentages
        if 'q3_top_countries' in self.results:
            cols = self.results['q3_top_countries']['columns']
            country_data = self.results['q3_top_countries']['data'][:20]
            total_country_patents = sum(row[cols.index('patent_count')] for row in country_data) or 1
            
            for idx, row in enumerate(country_data, 1):
                d = dict(zip(cols, row))
                patent_count = d.get('patent_count', 0)
                report['top_20_countries'].append({
                    'rank': idx,
                    'country': d.get('country'),
                    'patent_count': patent_count,
                    'inventor_count': d.get('inventor_count', 0),
                    'percentage': round(patent_count / total_country_patents * 100, 2)
                })

        # Patent trends (all years)
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            for row in sorted(self.results['q4_trends_over_time']['data'], 
                            key=lambda r: r[cols.index('year')]):
                d = dict(zip(cols, row))
                report['patent_trends'].append({
                    'year': d.get('year'),
                    'patent_count': d.get('patent_count')
                })

        # Summary statistics
        if report['top_50_inventors']:
            report['summary']['top_inventor'] = {
                'name': report['top_50_inventors'][0]['name'],
                'patents': report['top_50_inventors'][0]['patent_count']
            }
        
        if report['top_50_companies']:
            report['summary']['top_company'] = {
                'name': report['top_50_companies'][0]['name'],
                'patents': report['top_50_companies'][0]['patent_count']
            }
        
        if report['top_20_countries']:
            report['summary']['top_country'] = {
                'name': report['top_20_countries'][0]['country'],
                'patents': report['top_20_countries'][0]['patent_count']
            }

        output_file = self.output_dir / 'report.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"[+] Generated: report.json (comprehensive format)")
    
    def generate_console_report(self):
        """Generate comprehensive console report matching dashboard display"""
        report_text = []
        report_text.append("=" * 80)
        report_text.append("GLOBAL PATENT INTELLIGENCE DASHBOARD - COMPREHENSIVE REPORT")
        report_text.append("=" * 80)
        report_text.append(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

        # Total Patents
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = self.results['q4_trends_over_time']['data']
            pc_idx = cols.index('patent_count')
            total = sum(row[pc_idx] for row in data)
            report_text.append(f"TOTAL PATENTS PROCESSED: {total:,}\n")

        # ===== TOP 50 INVENTORS BY QUANTITY =====
        report_text.append("=" * 80)
        report_text.append("TOP 50 INVENTORS (BY PATENT COUNT)")
        report_text.append("=" * 80)
        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            for idx, row in enumerate(self.results['q1_top_inventors']['data'][:50], 1):
                d = dict(zip(cols, row))
                name = d.get('name', 'Unknown')[:30]
                country = d.get('country', 'Unknown')[:30]
                patents = d.get('patent_count', 0)
                report_text.append(f"{idx:2d}. {name:30s} | {patents:4d} patents | {country}")

        # ===== TOP 50 COMPANIES BY QUANTITY =====
        report_text.append("\n" + "=" * 80)
        report_text.append("TOP 50 COMPANIES (BY PATENT COUNT)")
        report_text.append("=" * 80)
        if 'q2_top_companies' in self.results:
            cols = self.results['q2_top_companies']['columns']
            for idx, row in enumerate(self.results['q2_top_companies']['data'][:50], 1):
                d = dict(zip(cols, row))
                name = d.get('name', 'Unknown')[:40]
                patents = d.get('patent_count', 0)
                report_text.append(f"{idx:2d}. {name:40s} | {patents:7,d} patents")

        # ===== TOP 20 COUNTRIES =====
        report_text.append("\n" + "=" * 80)
        report_text.append("TOP 20 COUNTRIES (BY PATENT PRODUCTION)")
        report_text.append("=" * 80)
        if 'q3_top_countries' in self.results:
            cols = self.results['q3_top_countries']['columns']
            data = self.results['q3_top_countries']['data'][:20]
            total_patents = sum(row[cols.index('patent_count')] for row in data)
            for idx, row in enumerate(data, 1):
                d = dict(zip(cols, row))
                country = d.get('country', 'Unknown')[:30]
                patents = d.get('patent_count', 0)
                inventors = d.get('inventor_count', 0)
                pct = (patents / total_patents * 100) if total_patents > 0 else 0
                report_text.append(
                    f"{idx:2d}. {country:30s} | {patents:7,d} patents | "
                    f"{inventors:6,d} inventors | {pct:5.1f}%"
                )

        # ===== PATENT TRENDS (LAST 15 YEARS) =====
        report_text.append("\n" + "=" * 80)
        report_text.append("PATENT TRENDS (LAST 15 YEARS)")
        report_text.append("=" * 80)
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = sorted(self.results['q4_trends_over_time']['data'], 
                         key=lambda r: r[cols.index('year')])
            data = data[-15:]  # Last 15 years
            
            # Calculate max for bar chart
            max_patents = max(row[cols.index('patent_count')] for row in data) if data else 1
            
            for row in data:
                d = dict(zip(cols, row))
                year = d.get('year', 0)
                count = d.get('patent_count', 0)
                bar_length = int((count / max_patents) * 40) if max_patents > 0 else 0
                bar = "█" * bar_length
                report_text.append(f"{year}: {count:7,d} patents {bar}")

        # ===== INVENTOR PRODUCTIVITY ANALYSIS (TOP 20) =====
        report_text.append("\n" + "=" * 80)
        report_text.append("TOP 20 INVENTORS - DETAILED PRODUCTIVITY ANALYSIS")
        report_text.append("=" * 80)
        report_text.append(f"{'Rank':<4} {'Name':<30} {'Patents':<8} {'Years':<6} {'Companies':<10} {'Collab':<8}")
        report_text.append("-" * 80)
        
        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            for idx, row in enumerate(self.results['q1_top_inventors']['data'][:20], 1):
                d = dict(zip(cols, row))
                name = d.get('name', 'Unknown')[:28]
                patents = d.get('patent_count', 0)
                
                # Try to get additional metrics if available
                companies = d.get('companies_involved', 0) if 'companies_involved' in d else '—'
                collab = d.get('collaborators', 0) if 'collaborators' in d else '—'
                years = d.get('years_active', 0) if 'years_active' in d else '—'
                
                report_text.append(f"{idx:<4} {name:<30} {patents:<8} {years!s:<6} {companies!s:<10} {collab!s:<8}")

        report_text.append("\n" + "=" * 80)
        report_text.append("KEY STATISTICS")
        report_text.append("=" * 80)
        
        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            top_inventor = self.results['q1_top_inventors']['data'][0]
            d = dict(zip(cols, top_inventor))
            report_text.append(f"Top Inventor: {d.get('name')} ({d.get('patent_count')} patents)")
        
        if 'q2_top_companies' in self.results:
            cols = self.results['q2_top_companies']['columns']
            top_company = self.results['q2_top_companies']['data'][0]
            d = dict(zip(cols, top_company))
            report_text.append(f"Top Company: {d.get('name')} ({d.get('patent_count'):,} patents)")
        
        if 'q3_top_countries' in self.results:
            cols = self.results['q3_top_countries']['columns']
            top_country = self.results['q3_top_countries']['data'][0]
            d = dict(zip(cols, top_country))
            report_text.append(f"Top Country: {d.get('country')} ({d.get('patent_count'):,} patents)")

        report_text.append("=" * 80)

        report_output = "\n".join(report_text)
        print("\n" + report_output)

        output_file = self.output_dir / 'report.txt'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_output)
        print(f"[+] Generated: report.txt")
    
    @staticmethod
    def _result_to_dataframe(result):
        """Convert query result to DataFrame"""
        df = pd.DataFrame(result['data'], columns=result['columns'])
        return df
