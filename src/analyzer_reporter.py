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
            print(f"✓ Generated: top_inventors.csv ({len(df)} rows)")
        
        # Top Companies
        if 'q2_top_companies' in self.results:
            df = self._result_to_dataframe(self.results['q2_top_companies'])
            df.to_csv(self.output_dir / 'top_companies.csv', index=False)
            print(f"✓ Generated: top_companies.csv ({len(df)} rows)")
        
        # Country Trends
        if 'q3_top_countries' in self.results:
            df = self._result_to_dataframe(self.results['q3_top_countries'])
            df.to_csv(self.output_dir / 'country_trends.csv', index=False)
            print(f"✓ Generated: country_trends.csv ({len(df)} rows)")
        
        # Time Trends
        if 'q4_trends_over_time' in self.results:
            df = self._result_to_dataframe(self.results['q4_trends_over_time'])
            df.to_csv(self.output_dir / 'patent_trends_by_year.csv', index=False)
            print(f"✓ Generated: patent_trends_by_year.csv ({len(df)} rows)")
        
        # Ranking
        if 'q7_ranking_query' in self.results:
            df = self._result_to_dataframe(self.results['q7_ranking_query'])
            df.to_csv(self.output_dir / 'inventor_rankings.csv', index=False)
            print(f"✓ Generated: inventor_rankings.csv ({len(df)} rows)")
    
    def generate_json_report(self):
        """Generate comprehensive JSON report"""
        report = {
            'metadata': {
                'generated': datetime.now().isoformat(),
                'title': 'Global Patent Intelligence Report'
            },
            'summary': {},
            'top_inventors': [],
            'top_companies': [],
            'top_countries': [],
            'trends': []
        }
        
        # Top Inventors
        if 'q1_top_inventors' in self.results:
            data = self.results['q1_top_inventors']['data'][:20]
            cols = self.results['q1_top_inventors']['columns']
            for row in data:
                report['top_inventors'].append(dict(zip(cols, row)))
        
        # Top Companies
        if 'q2_top_companies' in self.results:
            data = self.results['q2_top_companies']['data'][:20]
            cols = self.results['q2_top_companies']['columns']
            for row in data:
                report['top_companies'].append(dict(zip(cols, row)))
        
        # Top Countries
        if 'q3_top_countries' in self.results:
            data = self.results['q3_top_countries']['data'][:20]
            cols = self.results['q3_top_countries']['columns']
            for row in data:
                report['top_countries'].append(dict(zip(cols, row)))
        
        # Trends
        if 'q4_trends_over_time' in self.results:
            data = self.results['q4_trends_over_time']['data']
            cols = self.results['q4_trends_over_time']['columns']
            for row in data:
                report['trends'].append(dict(zip(cols, row)))
        
        # Calculate summary statistics
        if report['top_inventors']:
            total_patents = sum(inv['patent_count'] for inv in report['top_inventors'])
            report['summary']['total_patents'] = total_patents
            report['summary']['total_inventors'] = len(report['top_inventors'])
        
        if report['top_companies']:
            report['summary']['total_companies'] = len(report['top_companies'])
        
        if report['top_countries']:
            report['summary']['total_countries'] = len(report['top_countries'])
        
        # Write JSON file
        output_file = self.output_dir / 'report.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"✓ Generated: report.json")
    
    def generate_console_report(self):
        """Generate console report and save to text file"""
        report_text = []
        report_text.append("=" * 70)
        report_text.append("GLOBAL PATENT INTELLIGENCE REPORT".center(70))
        report_text.append("=" * 70)
        report_text.append(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        # Top Inventors
        report_text.append("\n" + "=" * 70)
        report_text.append("TOP 20 INVENTORS")
        report_text.append("=" * 70)
        if 'q1_top_inventors' in self.results:
            data = self.results['q1_top_inventors']['data'][:20]
            cols = self.results['q1_top_inventors']['columns']
            for idx, row in enumerate(data, 1):
                row_dict = dict(zip(cols, row))
                report_text.append(
                    f"{idx:2d}. {row_dict.get('name', 'Unknown'):<30} "
                    f"Patents: {row_dict.get('patent_count', 0):>6} | "
                    f"Country: {row_dict.get('country', 'N/A')}"
                )
        
        # Top Companies
        report_text.append("\n" + "=" * 70)
        report_text.append("TOP 20 COMPANIES")
        report_text.append("=" * 70)
        if 'q2_top_companies' in self.results:
            data = self.results['q2_top_companies']['data'][:20]
            cols = self.results['q2_top_companies']['columns']
            for idx, row in enumerate(data, 1):
                row_dict = dict(zip(cols, row))
                report_text.append(
                    f"{idx:2d}. {row_dict.get('name', 'Unknown'):<40} "
                    f"Patents: {row_dict.get('patent_count', 0):>6}"
                )
        
        # Top Countries
        report_text.append("\n" + "=" * 70)
        report_text.append("TOP COUNTRIES BY PATENT COUNT")
        report_text.append("=" * 70)
        if 'q3_top_countries' in self.results:
            data = self.results['q3_top_countries']['data'][:20]
            cols = self.results['q3_top_countries']['columns']
            for idx, row in enumerate(data, 1):
                row_dict = dict(zip(cols, row))
                report_text.append(
                    f"{idx:2d}. {row_dict.get('country', 'Unknown'):<20} "
                    f"Patents: {row_dict.get('patent_count', 0):>6} | "
                    f"Inventors: {row_dict.get('inventor_count', 0):>6}"
                )
        
        # Patent Trends
        report_text.append("\n" + "=" * 70)
        report_text.append("PATENT TRENDS BY YEAR (Last 20 Years)")
        report_text.append("=" * 70)
        if 'q4_trends_over_time' in self.results:
            data = self.results['q4_trends_over_time']['data']
            cols = self.results['q4_trends_over_time']['columns']
            # Show last 20 years
            data = list(reversed(data))[:20]
            for row in data:
                row_dict = dict(zip(cols, row))
                report_text.append(
                    f"Year {row_dict.get('year', 'N/A')}: {row_dict.get('patent_count', 0):>8} patents"
                )
        
        report_text.append("\n" + "=" * 70)
        report_text.append("END OF REPORT")
        report_text.append("=" * 70)
        
        # Print to console
        report_output = "\n".join(report_text)
        print("\n" + report_output)
        
        # Save to file
        output_file = self.output_dir / 'report.txt'
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_output)
        
        print(f"\n✓ Generated: report.txt")
    
    @staticmethod
    def _result_to_dataframe(result):
        """Convert query result to DataFrame"""
        df = pd.DataFrame(result['data'], columns=result['columns'])
        return df
