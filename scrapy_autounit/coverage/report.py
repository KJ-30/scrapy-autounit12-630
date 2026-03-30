import json
import os
from datetime import datetime
from collections import defaultdict


class CoverageReport:
    """
    Represents a coverage report for scrapy-autounit tests.
    Compatible with pytest-html format.
    """

    def __init__(self, project_dir=None):
        self.project_dir = project_dir or os.getcwd()
        self.spider_coverage = defaultdict(lambda: {
            'callbacks': {},
            'total_fixtures': 0,
            'passed': 0,
            'failed': 0,
            'errors': 0
        })
        self.timestamp = datetime.now().isoformat()
        self.duration = 0.0

    def add_fixture_result(self, spider_name, callback_name, fixture_name,
                          status, duration=0.0, error_msg=None):
        """
        Add a fixture test result to the coverage report.

        Args:
            spider_name: Name of the spider
            callback_name: Name of the callback
            fixture_name: Name of the fixture file
            status: 'passed', 'failed', or 'error'
            duration: Test execution time in seconds
            error_msg: Error message if status is failed or error
        """
        spider_data = self.spider_coverage[spider_name]

        if callback_name not in spider_data['callbacks']:
            spider_data['callbacks'][callback_name] = {
                'fixtures': {},
                'total': 0,
                'passed': 0,
                'failed': 0,
                'errors': 0
            }

        callback_data = spider_data['callbacks'][callback_name]

        callback_data['fixtures'][fixture_name] = {
            'status': status,
            'duration': duration,
            'error': error_msg
        }

        callback_data['total'] += 1
        spider_data['total_fixtures'] += 1

        if status == 'passed':
            callback_data['passed'] += 1
            spider_data['passed'] += 1
        elif status == 'failed':
            callback_data['failed'] += 1
            spider_data['failed'] += 1
        else:
            callback_data['errors'] += 1
            spider_data['errors'] += 1

    def get_summary(self):
        """Get a summary of the coverage report."""
        total_fixtures = sum(s['total_fixtures'] for s in self.spider_coverage.values())
        total_passed = sum(s['passed'] for s in self.spider_coverage.values())
        total_failed = sum(s['failed'] for s in self.spider_coverage.values())
        total_errors = sum(s['errors'] for s in self.spider_coverage.values())

        coverage_percentage = 0.0
        if total_fixtures > 0:
            coverage_percentage = (total_passed / total_fixtures) * 100

        return {
            'timestamp': self.timestamp,
            'duration': self.duration,
            'total_fixtures': total_fixtures,
            'passed': total_passed,
            'failed': total_failed,
            'errors': total_errors,
            'coverage_percentage': round(coverage_percentage, 2),
            'spiders': len(self.spider_coverage)
        }

    def to_dict(self):
        """Convert the report to a dictionary."""
        return {
            'summary': self.get_summary(),
            'spiders': dict(self.spider_coverage),
            'metadata': {
                'generator': 'scrapy-autounit',
                'version': '0.0.32',
                'project_dir': self.project_dir
            }
        }

    def to_json(self):
        """Convert the report to JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    def save_json(self, filepath=None):
        """Save the report as JSON file."""
        if filepath is None:
            filepath = os.path.join(self.project_dir, 'autounit_coverage.json')

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(self.to_json())

        return filepath

    def generate_html(self, filepath=None):
        """Generate HTML coverage report compatible with pytest-html."""
        if filepath is None:
            filepath = os.path.join(self.project_dir, 'autounit_coverage.html')

        summary = self.get_summary()

        html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Scrapy-AutoUnit Coverage Report</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            border-bottom: 2px solid #4CAF50;
            padding-bottom: 10px;
        }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin: 20px 0;
        }}
        .summary-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        .summary-card.passed {{
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        }}
        .summary-card.failed {{
            background: linear-gradient(135deg, #f44336 0%, #da190b 100%);
        }}
        .summary-card.warning {{
            background: linear-gradient(135deg, #ff9800 0%, #f57c00 100%);
        }}
        .summary-card h3 {{
            margin: 0 0 10px 0;
            font-size: 14px;
            opacity: 0.9;
        }}
        .summary-card .value {{
            font-size: 32px;
            font-weight: bold;
        }}
        .spider-section {{
            margin: 30px 0;
            border: 1px solid #ddd;
            border-radius: 8px;
            overflow: hidden;
        }}
        .spider-header {{
            background-color: #f8f9fa;
            padding: 15px 20px;
            font-weight: bold;
            font-size: 18px;
            color: #333;
        }}
        .callback-section {{
            padding: 15px 20px;
            border-top: 1px solid #eee;
        }}
        .callback-name {{
            font-weight: bold;
            color: #555;
            margin-bottom: 10px;
        }}
        .fixture-list {{
            margin-left: 20px;
        }}
        .fixture-item {{
            display: flex;
            align-items: center;
            padding: 8px;
            margin: 5px 0;
            border-radius: 4px;
            background-color: #f8f9fa;
        }}
        .fixture-item.passed {{
            border-left: 4px solid #4CAF50;
        }}
        .fixture-item.failed {{
            border-left: 4px solid #f44336;
        }}
        .fixture-item.error {{
            border-left: 4px solid #ff9800;
        }}
        .status-badge {{
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            font-weight: bold;
            margin-right: 10px;
        }}
        .status-badge.passed {{
            background-color: #4CAF50;
            color: white;
        }}
        .status-badge.failed {{
            background-color: #f44336;
            color: white;
        }}
        .status-badge.error {{
            background-color: #ff9800;
            color: white;
        }}
        .error-message {{
            color: #f44336;
            font-size: 12px;
            margin-top: 5px;
            margin-left: 70px;
        }}
        .progress-bar {{
            width: 100%;
            height: 30px;
            background-color: #e0e0e0;
            border-radius: 15px;
            overflow: hidden;
            margin: 20px 0;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #4CAF50 0%, #8BC34A 100%);
            transition: width 0.3s ease;
        }}
        .progress-fill.low {{
            background: linear-gradient(90deg, #f44336 0%, #ff9800 100%);
        }}
        .progress-fill.medium {{
            background: linear-gradient(90deg, #ff9800 0%, #FFC107 100%);
        }}
        .metadata {{
            color: #666;
            font-size: 12px;
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 15px 0;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }}
        th {{
            background-color: #f8f9fa;
            font-weight: bold;
            color: #555;
        }}
        tr:hover {{
            background-color: #f5f5f5;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>Scrapy-AutoUnit Coverage Report</h1>

        <div class="summary">
            <div class="summary-card">
                <h3>Total Fixtures</h3>
                <div class="value">{summary['total_fixtures']}</div>
            </div>
            <div class="summary-card passed">
                <h3>Passed</h3>
                <div class="value">{summary['passed']}</div>
            </div>
            <div class="summary-card failed">
                <h3>Failed</h3>
                <div class="value">{summary['failed']}</div>
            </div>
            <div class="summary-card warning">
                <h3>Errors</h3>
                <div class="value">{summary['errors']}</div>
            </div>
            <div class="summary-card">
                <h3>Coverage</h3>
                <div class="value">{summary['coverage_percentage']:.1f}%</div>
            </div>
            <div class="summary-card">
                <h3>Spiders</h3>
                <div class="value">{summary['spiders']}</div>
            </div>
        </div>

        <div class="progress-bar">
            <div class="progress-fill {'low' if summary['coverage_percentage'] < 50 else 'medium' if summary['coverage_percentage'] < 80 else ''}"
                 style="width: {summary['coverage_percentage']}%"></div>
        </div>
'''

        # Add spider details
        for spider_name, spider_data in sorted(self.spider_coverage.items()):
            spider_passed = spider_data['passed']
            spider_total = spider_data['total_fixtures']
            spider_coverage = (spider_passed / spider_total * 100) if spider_total > 0 else 0

            html_content += f'''
        <div class="spider-section">
            <div class="spider-header">
                {spider_name} - {spider_coverage:.1f}% ({spider_passed}/{spider_total})
            </div>
'''

            # Add callback table
            html_content += '''
            <table>
                <thead>
                    <tr>
                        <th>Callback</th>
                        <th>Total</th>
                        <th>Passed</th>
                        <th>Failed</th>
                        <th>Errors</th>
                        <th>Coverage</th>
                    </tr>
                </thead>
                <tbody>
'''

            for callback_name, callback_data in sorted(spider_data['callbacks'].items()):
                callback_total = callback_data['total']
                callback_passed = callback_data['passed']
                callback_failed = callback_data['failed']
                callback_errors = callback_data['errors']
                callback_coverage = (callback_passed / callback_total * 100) if callback_total > 0 else 0

                html_content += f'''
                    <tr>
                        <td><strong>{callback_name}</strong></td>
                        <td>{callback_total}</td>
                        <td style="color: #4CAF50;">{callback_passed}</td>
                        <td style="color: #f44336;">{callback_failed}</td>
                        <td style="color: #ff9800;">{callback_errors}</td>
                        <td>{callback_coverage:.1f}%</td>
                    </tr>
'''

            html_content += '''
                </tbody>
            </table>
'''

            # Add fixture details
            for callback_name, callback_data in sorted(spider_data['callbacks'].items()):
                html_content += f'''
            <div class="callback-section">
                <div class="callback-name">{callback_name}</div>
                <div class="fixture-list">
'''
                for fixture_name, fixture_info in sorted(callback_data['fixtures'].items()):
                    status = fixture_info['status']
                    error_msg = fixture_info.get('error', '')

                    html_content += f'''
                    <div class="fixture-item {status}">
                        <span class="status-badge {status}">{status.upper()}</span>
                        <span>{fixture_name}</span>
                    </div>
'''
                    if error_msg:
                        html_content += f'''
                    <div class="error-message">{error_msg}</div>
'''

                html_content += '''
                </div>
            </div>
'''

            html_content += '''
        </div>
'''

        html_content += f'''
        <div class="metadata">
            <p><strong>Generated:</strong> {summary['timestamp']}</p>
            <p><strong>Duration:</strong> {summary['duration']:.2f}s</p>
            <p><strong>Project:</strong> {self.project_dir}</p>
            <p><strong>Generator:</strong> scrapy-autounit v0.0.32</p>
        </div>
    </div>
</body>
</html>
'''

        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return filepath
