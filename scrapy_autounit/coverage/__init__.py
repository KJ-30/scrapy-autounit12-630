import json
import os
import sys
from datetime import datetime
from glob import glob


class CoverageReporter:
    """Generates coverage reports for autounit fixtures"""

    def __init__(self, settings):
        self.settings = settings
        self.base_path = settings.get('AUTOUNIT_BASE_PATH', default='autounit')
        self.coverage_dir = os.path.join(self.base_path, 'coverage')
        self.html_report_path = os.path.join(self.coverage_dir, 'autounit_coverage.html')
        self.json_report_path = os.path.join(self.coverage_dir, 'autounit_coverage.json')
        self.threshold = settings.getint('AUTOUNIT_COVERAGE_THRESHOLD', 80)
        self._ensure_dir()

    def _ensure_dir(self):
        """Create coverage directory if it doesn't exist"""
        os.makedirs(self.coverage_dir, exist_ok=True)

    def _get_all_fixtures(self):
        """Get all fixture files from the tests directory"""
        fixtures = []
        tests_dir = os.path.join(self.base_path, 'tests')
        if not os.path.exists(tests_dir):
            return fixtures

        for root, _, files in os.walk(tests_dir):
            for file in files:
                if file.endswith('.bin'):
                    rel_path = os.path.relpath(os.path.join(root, file), self.base_path)
                    fixtures.append({
                        'path': rel_path,
                        'full_path': os.path.join(root, file),
                        'spider': rel_path.split(os.sep)[1] if len(rel_path.split(os.sep)) > 1 else 'unknown',
                        'callback': rel_path.split(os.sep)[-2] if len(rel_path.split(os.sep)) > 2 else 'unknown',
                        'filename': file,
                        'tested': False,
                        'last_tested': None,
                    })
        return fixtures

    def _get_tested_fixtures(self):
        """Get fixtures that have been tested by checking for __pycache__ or test execution markers"""
        tested = set()
        tests_dir = os.path.join(self.base_path, 'tests')

        # Check for __pycache__ directories as indicator of test execution
        for root, dirs, _ in os.walk(tests_dir):
            if '__pycache__' in dirs:
                pycache_dir = os.path.join(root, '__pycache__')
                for cache_file in os.listdir(pycache_dir):
                    if cache_file.endswith('.pyc'):
                        # Get the test file path
                        test_file = cache_file.rsplit('.', 1)[0] + '.py'
                        test_path = os.path.join(root, test_file)
                        if os.path.exists(test_path):
                            # Find fixtures in the same directory
                            for fixture in glob(os.path.join(root, '*.bin')):
                                rel_path = os.path.relpath(fixture, self.base_path)
                                tested.add(rel_path)

        return tested

    def collect_coverage_data(self):
        """Collect coverage data from fixtures"""
        all_fixtures = self._get_all_fixtures()
        tested_fixtures = self._get_tested_fixtures()

        for fixture in all_fixtures:
            if fixture['path'] in tested_fixtures:
                fixture['tested'] = True
                fixture['last_tested'] = datetime.now().isoformat()

        return all_fixtures

    def calculate_coverage(self, fixtures):
        """Calculate coverage percentage"""
        if not fixtures:
            return 0.0

        tested = sum(1 for f in fixtures if f['tested'])
        total = len(fixtures)
        return (tested / total) * 100

    def generate_html_report(self, fixtures, coverage):
        """Generate HTML coverage report compatible with pytest-html"""
        template = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Autounit Coverage Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background: #f5f5f5; padding: 20px; border-radius: 5px; margin-bottom: 20px; }
        .coverage-summary { font-size: 1.2em; margin-bottom: 20px; }
        .coverage-bar { height: 30px; background: #e0e0e0; border-radius: 5px; overflow: hidden; margin: 10px 0; }
        .coverage-fill { height: 100%; transition: width 0.5s; }
        .coverage-fill.pass { background: #4CAF50; }
        .coverage-fill.fail { background: #f44336; }
        .fixture-table { width: 100%; border-collapse: collapse; }
        .fixture-table th, .fixture-table td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        .fixture-table th { background: #f5f5f5; }
        .status-tested { color: #4CAF50; font-weight: bold; }
        .status-untested { color: #f44336; font-weight: bold; }
        .spider-section { margin: 20px 0; }
        .spider-header { background: #e8f4f8; padding: 10px; border-radius: 5px; cursor: pointer; }
        .spider-content { display: none; padding: 10px; }
        .spider-content.open { display: block; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Autounit Coverage Report</h1>
        <p>Generated: {{ generated_at }}</p>
    </div>

    <div class="coverage-summary">
        <h2>Coverage Summary</h2>
        <p>Total Fixtures: {{ total_fixtures }}</p>
        <p>Tested Fixtures: {{ tested_fixtures }}</p>
        <p>Coverage: <strong>{{ coverage }}%</strong> (Threshold: {{ threshold }}%)</p>
        <div class="coverage-bar">
            <div class="coverage-fill {{ pass_fail }}" style="width: {{ coverage }}%"></div>
        </div>
        <p class="status-{{ pass_fail }}">
            {% if pass_fail == 'pass' %}
                ✓ Coverage meets or exceeds threshold
            {% else %}
                ✗ Coverage is below threshold
            {% endif %}
        </p>
    </div>

    <h2>Fixture Details</h2>
    {% for spider, spider_fixtures in fixtures_by_spider.items() %}
    <div class="spider-section">
        <div class="spider-header" onclick="toggleSection(this)">
            <h3>Spider: {{ spider }} ({{ spider_fixtures|length }} fixtures)</h3>
        </div>
        <div class="spider-content">
            <table class="fixture-table">
                <thead>
                    <tr>
                        <th>Callback</th>
                        <th>Fixture</th>
                        <th>Status</th>
                        <th>Last Tested</th>
                    </tr>
                </thead>
                <tbody>
                    {% for fixture in spider_fixtures %}
                    <tr>
                        <td>{{ fixture.callback }}</td>
                        <td>{{ fixture.filename }}</td>
                        <td class="status-{{ 'tested' if fixture.tested else 'untested' }}">
                            {{ 'Tested' if fixture.tested else 'Untested' }}
                        </td>
                        <td>{{ fixture.last_tested or 'Never' }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    {% endfor %}

    <script>
        function toggleSection(header) {
            const content = header.nextElementSibling;
            content.classList.toggle('open');
        }
    </script>
</body>
</html>"""

        # Group fixtures by spider
        fixtures_by_spider = {}
        for fixture in fixtures:
            spider = fixture['spider']
            if spider not in fixtures_by_spider:
                fixtures_by_spider[spider] = []
            fixtures_by_spider[spider].append(fixture)

        # Prepare template variables
        pass_fail = 'pass' if coverage >= self.threshold else 'fail'
        template_vars = {
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_fixtures': len(fixtures),
            'tested_fixtures': sum(1 for f in fixtures if f['tested']),
            'coverage': round(coverage, 2),
            'threshold': self.threshold,
            'pass_fail': pass_fail,
            'fixtures_by_spider': fixtures_by_spider,
        }

        # Simple template rendering (avoid external dependencies)
        html = template
        for key, value in template_vars.items():
            if isinstance(value, str):
                html = html.replace('{{ ' + key + ' }}', value)
            elif isinstance(value, (int, float)):
                html = html.replace('{{ ' + key + ' }}', str(value))

        # Handle conditional sections
        if pass_fail == 'pass':
            html = html.replace('{% if pass_fail == \'pass\' %}', '').replace('{% else %}', '<!--').replace('{% endif %}', '-->')
        else:
            html = html.replace('{% if pass_fail == \'pass\' %}', '<!--').replace('{% else %}', '').replace('{% endif %}', '-->')

        # Remove template tags that weren't handled (simplified for this example)
        import re
        html = re.sub(r'\{%.*?%\}', '', html)
        html = re.sub(r'\{\{.*?\}\}', '', html)

        with open(self.html_report_path, 'w', encoding='utf-8') as f:
            f.write(html)

    def generate_json_report(self, fixtures, coverage):
        """Generate JSON coverage report"""
        report = {
            'metadata': {
                'generated_at': datetime.now().isoformat(),
                'version': '1.0',
                'threshold': self.threshold,
            },
            'summary': {
                'total_fixtures': len(fixtures),
                'tested_fixtures': sum(1 for f in fixtures if f['tested']),
                'coverage_percentage': round(coverage, 2),
                'threshold_met': coverage >= self.threshold,
            },
            'fixtures': fixtures,
        }

        with open(self.json_report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)

    def generate_reports(self):
        """Generate both HTML and JSON coverage reports"""
        fixtures = self.collect_coverage_data()
        coverage = self.calculate_coverage(fixtures)

        self.generate_html_report(fixtures, coverage)
        self.generate_json_report(fixtures, coverage)

        print(f"Coverage reports generated successfully:")
        print(f"  HTML: {self.html_report_path}")
        print(f"  JSON: {self.json_report_path}")
        print(f"  Coverage: {coverage:.2f}% (threshold: {self.threshold}%)")

        if coverage < self.threshold:
            print(f"WARNING: Coverage is below threshold of {self.threshold}%")
            return 1

        return 0
