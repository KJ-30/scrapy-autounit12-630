import json
import os
from datetime import datetime
from collections import defaultdict


class CoverageCollector:
    def __init__(self):
        self.spiders = defaultdict(lambda: {
            'callbacks': defaultdict(lambda: {
                'fixtures': [],
                'tested': 0,
                'total': 0
            }),
            'total_fixtures': 0,
            'tested_fixtures': 0
        })
        self.project_total = 0
        self.project_tested = 0

    def add_fixture(self, spider_name, callback_name, fixture_name, is_tested=True):
        self.spiders[spider_name]['callbacks'][callback_name]['fixtures'].append({
            'name': fixture_name,
            'tested': is_tested
        })
        self.spiders[spider_name]['callbacks'][callback_name]['total'] += 1
        self.spiders[spider_name]['total_fixtures'] += 1
        self.project_total += 1

        if is_tested:
            self.spiders[spider_name]['callbacks'][callback_name]['tested'] += 1
            self.spiders[spider_name]['tested_fixtures'] += 1
            self.project_tested += 1

    def get_coverage_percentage(self, tested, total):
        if total == 0:
            return 0.0
        return round((tested / total) * 100, 2)

    def to_dict(self):
        result = {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_fixtures': self.project_total,
                'tested_fixtures': self.project_tested,
                'coverage_percentage': self.get_coverage_percentage(
                    self.project_tested, self.project_total
                )
            },
            'spiders': {}
        }

        for spider_name, spider_data in self.spiders.items():
            result['spiders'][spider_name] = {
                'total_fixtures': spider_data['total_fixtures'],
                'tested_fixtures': spider_data['tested_fixtures'],
                'coverage_percentage': self.get_coverage_percentage(
                    spider_data['tested_fixtures'],
                    spider_data['total_fixtures']
                ),
                'callbacks': {}
            }

            for callback_name, callback_data in spider_data['callbacks'].items():
                result['spiders'][spider_name]['callbacks'][callback_name] = {
                    'total_fixtures': callback_data['total'],
                    'tested_fixtures': callback_data['tested'],
                    'coverage_percentage': self.get_coverage_percentage(
                        callback_data['tested'],
                        callback_data['total']
                    ),
                    'fixtures': callback_data['fixtures']
                }

        return result


class CoverageReport:
    def __init__(self, collector, output_dir='.', threshold=80):
        self.collector = collector
        self.output_dir = output_dir
        self.threshold = threshold

    def _generate_html(self, data):
        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="en">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <meta name="viewport" content="width=device-width, initial-scale=1.0">',
            '    <title>Autounit Coverage Report</title>',
            '    <style>',
            '        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }',
            '        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }',
            '        h1 { color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; }',
            '        h2 { color: #555; margin-top: 30px; }',
            '        .summary { background: #e8f5e9; padding: 15px; border-radius: 4px; margin-bottom: 20px; }',
            '        .summary-item { display: inline-block; margin-right: 30px; }',
            '        .summary-label { font-weight: bold; color: #666; }',
            '        .summary-value { font-size: 1.2em; color: #333; }',
            '        .progress-bar { background: #e0e0e0; border-radius: 4px; height: 20px; overflow: hidden; }',
            '        .progress-fill { height: 100%; transition: width 0.3s; }',
            '        .progress-high { background: #4CAF50; }',
            '        .progress-medium { background: #FF9800; }',
            '        .progress-low { background: #f44336; }',
            '        table { width: 100%; border-collapse: collapse; margin-top: 15px; }',
            '        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }',
            '        th { background: #f5f5f5; font-weight: bold; }',
            '        tr:hover { background: #f9f9f9; }',
            '        .coverage-high { color: #4CAF50; font-weight: bold; }',
            '        .coverage-medium { color: #FF9800; font-weight: bold; }',
            '        .coverage-low { color: #f44336; font-weight: bold; }',
            '        .spider-section { margin-bottom: 30px; border: 1px solid #ddd; border-radius: 4px; padding: 15px; }',
            '        .timestamp { color: #888; font-size: 0.9em; }',
            '        .threshold-warning { background: #fff3e0; border: 1px solid #FF9800; padding: 10px; border-radius: 4px; margin-bottom: 20px; }',
            '    </style>',
            '</head>',
            '<body>',
            '    <div class="container">',
            '        <h1>Autounit Coverage Report</h1>',
            '        <p class="timestamp">Generated: {}</p>'.format(data['timestamp']),
        ]

        summary = data['summary']
        coverage_pct = summary['coverage_percentage']

        if coverage_pct < self.threshold:
            html_parts.extend([
                '        <div class="threshold-warning">',
                '            <strong>Warning:</strong> Coverage ({}%) is below threshold ({}%)'.format(
                    coverage_pct, self.threshold
                ),
                '        </div>',
            ])

        progress_class = 'progress-high' if coverage_pct >= 80 else (
            'progress-medium' if coverage_pct >= 50 else 'progress-low'
        )

        html_parts.extend([
            '        <div class="summary">',
            '            <div class="summary-item">',
            '                <span class="summary-label">Total Fixtures:</span>',
            '                <span class="summary-value">{}</span>'.format(summary['total_fixtures']),
            '            </div>',
            '            <div class="summary-item">',
            '                <span class="summary-label">Tested Fixtures:</span>',
            '                <span class="summary-value">{}</span>'.format(summary['tested_fixtures']),
            '            </div>',
            '            <div class="summary-item">',
            '                <span class="summary-label">Coverage:</span>',
            '                <span class="summary-value">{}%</span>'.format(coverage_pct),
            '            </div>',
            '        </div>',
            '        <div class="progress-bar">',
            '            <div class="progress-fill {}" style="width: {}%"></div>'.format(
                progress_class, min(coverage_pct, 100)
            ),
            '        </div>',
        ])

        for spider_name, spider_data in data['spiders'].items():
            spider_coverage = spider_data['coverage_percentage']
            spider_class = 'coverage-high' if spider_coverage >= 80 else (
                'coverage-medium' if spider_coverage >= 50 else 'coverage-low'
            )

            html_parts.extend([
            '        <div class="spider-section">',
            '            <h2>Spider: <span class="{}">{} ({}%)</span></h2>'.format(
                    spider_class, spider_name, spider_coverage
                ),
            '            <table>',
            '                <thead>',
            '                    <tr>',
            '                        <th>Callback</th>',
            '                        <th>Total Fixtures</th>',
            '                        <th>Tested</th>',
            '                        <th>Coverage</th>',
            '                    </tr>',
            '                </thead>',
            '                <tbody>',
            ])

            for callback_name, callback_data in spider_data['callbacks'].items():
                cb_coverage = callback_data['coverage_percentage']
                cb_class = 'coverage-high' if cb_coverage >= 80 else (
                    'coverage-medium' if cb_coverage >= 50 else 'coverage-low'
                )
                html_parts.append(
            '                    <tr>'
            '                        <td>{}</td>'
            '                        <td>{}</td>'
            '                        <td>{}</td>'
            '                        <td class="{}">{}%</td>'
            '                    </tr>'.format(
                        callback_name,
                        callback_data['total_fixtures'],
                        callback_data['tested_fixtures'],
                        cb_class, cb_coverage
                    )
                )

            html_parts.extend([
            '                </tbody>',
            '            </table>',
            '        </div>',
            ])

        html_parts.extend([
            '    </div>',
            '</body>',
            '</html>',
        ])

        return '\n'.join(html_parts)

    def generate(self):
        data = self.collector.to_dict()

        json_path = os.path.join(self.output_dir, 'autounit_coverage.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        html_path = os.path.join(self.output_dir, 'autounit_coverage.html')
        html_content = self._generate_html(data)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return json_path, html_path

    def check_threshold(self):
        data = self.collector.to_dict()
        coverage_pct = data['summary']['coverage_percentage']
        return coverage_pct >= self.threshold, coverage_pct
