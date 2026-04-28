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
        """Generate all report formats"""
        self.generate_csv_reports()
        self.generate_json_report()
        self.generate_console_report()
    
    def generate_csv_reports(self):
        """Generate individual CSV reports"""
        
        # Top Inventors
        if 'q1_top_inventors' in self.results:
            df = self._result_to_dataframe(self.results['q1_top_inventors'])
            df.to_csv(self.output_dir / 'top_inventors.csv', index=False)
            print(f"[+] Generated: top_inventors.csv ({len(df)} rows)")
        
        # Top Companies
        if 'q2_top_companies' in self.results:
            df = self._result_to_dataframe(self.results['q2_top_companies'])
            df.to_csv(self.output_dir / 'top_companies.csv', index=False)
            print(f"[+] Generated: top_companies.csv ({len(df)} rows)")
        
        # Country Trends
        if 'q3_top_countries' in self.results:
            df = self._result_to_dataframe(self.results['q3_top_countries'])
            df.to_csv(self.output_dir / 'country_trends.csv', index=False)
            print(f"[+] Generated: country_trends.csv ({len(df)} rows)")
        
        # Time Trends
        if 'q4_trends_over_time' in self.results:
            df = self._result_to_dataframe(self.results['q4_trends_over_time'])
            df.to_csv(self.output_dir / 'patent_trends_by_year.csv', index=False)
            print(f"[+] Generated: patent_trends_by_year.csv ({len(df)} rows)")
        
        # Ranking
        if 'q7_ranking_query' in self.results:
            df = self._result_to_dataframe(self.results['q7_ranking_query'])
            df.to_csv(self.output_dir / 'inventor_rankings.csv', index=False)
            print(f"[+] Generated: inventor_rankings.csv ({len(df)} rows)")
    
    def generate_json_report(self):
        """Generate comprehensive JSON report matching assignment format"""
        total_patents = 0
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = self.results['q4_trends_over_time']['data']
            pc_idx = cols.index('patent_count')
            total_patents = sum(row[pc_idx] for row in data)

        report = {
            'total_patents': total_patents,
            'top_inventors': [],
            'top_companies': [],
            'top_countries': []
        }

        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            for row in self.results['q1_top_inventors']['data'][:20]:
                d = dict(zip(cols, row))
                report['top_inventors'].append({'name': d.get('name'), 'patents': d.get('patent_count')})

        if 'q2_top_companies' in self.results:
            cols = self.results['q2_top_companies']['columns']
            for row in self.results['q2_top_companies']['data'][:20]:
                d = dict(zip(cols, row))
                report['top_companies'].append({'name': d.get('name'), 'patents': d.get('patent_count')})

        if 'q3_top_countries' in self.results:
            cols = self.results['q3_top_countries']['columns']
            data = self.results['q3_top_countries']['data'][:20]
            total_country_patents = sum(row[cols.index('patent_count')] for row in data) or 1
            for row in data:
                d = dict(zip(cols, row))
                report['top_countries'].append({
                    'country': d.get('country'),
                    'share': round(d.get('patent_count', 0) / total_country_patents, 4)
                })

        output_file = self.output_dir / 'report.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, default=str)
        print(f"[+] Generated: report.json")
    
    def generate_console_report(self):
        """Generate console report matching assignment format"""
        report_text = []
        report_text.append("==================== PATENT REPORT ====================")
        report_text.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = self.results['q4_trends_over_time']['data']
            pc_idx = cols.index('patent_count')
            total = sum(row[pc_idx] for row in data)
            report_text.append(f"Total Patents: {total:,}")

        report_text.append("\nTop Inventors:")
        if 'q1_top_inventors' in self.results:
            cols = self.results['q1_top_inventors']['columns']
            for idx, row in enumerate(self.results['q1_top_inventors']['data'][:10], 1):
                d = dict(zip(cols, row))
                report_text.append(f"  {idx}. {d.get('name')} - {d.get('patent_count')} | {d.get('country', 'N/A')}")

        report_text.append("\nTop Companies:")
        if 'q2_top_companies' in self.results:
            cols = self.results['q2_top_companies']['columns']
            for idx, row in enumerate(self.results['q2_top_companies']['data'][:10], 1):
                d = dict(zip(cols, row))
                report_text.append(f"  {idx}. {d.get('name')} - {d.get('patent_count'):,}")

        report_text.append("\nTop Countries:")
        if 'q3_top_countries' in self.results:
            cols = self.results['q3_top_countries']['columns']
            for idx, row in enumerate(self.results['q3_top_countries']['data'][:10], 1):
                d = dict(zip(cols, row))
                report_text.append(f"  {idx}. {d.get('country')} - {d.get('patent_count'):,} patents")

        report_text.append("\nPatent Trends (Last 10 Years):")
        if 'q4_trends_over_time' in self.results:
            cols = self.results['q4_trends_over_time']['columns']
            data = list(reversed(self.results['q4_trends_over_time']['data']))[:10]
            for row in data:
                d = dict(zip(cols, row))
                report_text.append(f"  {d.get('year')}: {d.get('patent_count'):,} patents")

        report_text.append("======================================================")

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
