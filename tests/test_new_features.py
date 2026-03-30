import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import importlib.util

def load_module_direct(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

base_sanitizer = load_module_direct(
    'scrapy_autounit.sanitizers.base',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'sanitizers', 'base.py')
)

api_sanitizer = load_module_direct(
    'scrapy_autounit.sanitizers.api_sanitizer',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'sanitizers', 'api_sanitizer.py')
)

cookie_sanitizer = load_module_direct(
    'scrapy_autounit.sanitizers.cookie_sanitizer',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'sanitizers', 'cookie_sanitizer.py')
)

pii_sanitizer = load_module_direct(
    'scrapy_autounit.sanitizers.pii_sanitizer',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'sanitizers', 'pii_sanitizer.py')
)

manager_module = load_module_direct(
    'scrapy_autounit.sanitizers.manager',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'sanitizers', 'manager.py')
)

coverage_module = load_module_direct(
    'scrapy_autounit.coverage.report',
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 'scrapy_autounit', 'coverage', 'report.py')
)

APISanitizer = api_sanitizer.APISanitizer
CookieSanitizer = cookie_sanitizer.CookieSanitizer
PIISanitizer = pii_sanitizer.PIISanitizer
SanitizerManager = manager_module.SanitizerManager
CoverageCollector = coverage_module.CoverageCollector
CoverageReport = coverage_module.CoverageReport


def test_api_sanitizer():
    print("Testing APISanitizer...")
    sanitizer = APISanitizer()
    
    data = {
        'api_key': 'sk-1234567890abcdefghijklmnopqrst',
        'other_field': 'normal_value'
    }
    result = sanitizer.sanitize_dict(data)
    assert result['api_key'] != 'sk-1234567890abcdefghijklmnopqrst', "API key should be sanitized"
    assert result['other_field'] == 'normal_value', "Normal field should not be changed"
    print("  - API key sanitization: PASSED")


def test_cookie_sanitizer():
    print("Testing CookieSanitizer...")
    sanitizer = CookieSanitizer()
    
    cookie_string = 'session=abc123def456; user=john; token=secret123'
    result = sanitizer.sanitize(cookie_string)
    assert 'session=' in result, "Session cookie name should be preserved"
    print("  - Cookie string sanitization: PASSED")
    
    headers = {
        'Cookie': 'session=secret123; user=john',
        'Content-Type': 'application/json'
    }
    result = sanitizer.sanitize_headers(headers)
    assert result['Content-Type'] == 'application/json', "Non-cookie header should not change"
    print("  - Header sanitization: PASSED")


def test_pii_sanitizer():
    print("Testing PIISanitizer...")
    sanitizer = PIISanitizer()
    
    text = 'Contact us at john.doe@example.com for help'
    result = sanitizer.sanitize(text)
    assert 'john.doe@example.com' not in result, "Email should be sanitized"
    assert '@example.com' in result, "Domain should be preserved"
    print("  - Email sanitization: PASSED")
    
    text = 'SSN: 123-45-6789'
    result = sanitizer.sanitize(text)
    assert '***-**-****' in result, "SSN should be masked"
    print("  - SSN sanitization: PASSED")


def test_sanitizer_manager():
    print("Testing SanitizerManager...")
    manager = SanitizerManager()
    assert 'api' in manager.get_active_rules(), "API rule should be active"
    assert 'cookie' in manager.get_active_rules(), "Cookie rule should be active"
    assert 'pii' in manager.get_active_rules(), "PII rule should be active"
    print("  - Default rules: PASSED")
    
    data = {
        'api_key': 'sk-1234567890abcdefghijklmnopqrst',
        'email': 'user@example.com',
        'session': 'secret123',
        'normal': 'value'
    }
    result = manager.sanitize(data)
    assert result['api_key'] != 'sk-1234567890abcdefghijklmnopqrst', "API key should be sanitized"
    assert result['email'] != 'user@example.com', "Email should be sanitized"
    print("  - Combined sanitization: PASSED")


def test_coverage_collector():
    print("Testing CoverageCollector...")
    collector = CoverageCollector()
    
    collector.add_fixture('test_spider', 'parse', 'fixture1.bin')
    data = collector.to_dict()
    assert data['summary']['total_fixtures'] == 1, "Total fixtures should be 1"
    assert 'test_spider' in data['spiders'], "Spider should be in results"
    print("  - Add fixture: PASSED")
    
    collector2 = CoverageCollector()
    collector2.add_fixture('spider1', 'parse', 'fixture1.bin', is_tested=True)
    collector2.add_fixture('spider1', 'parse', 'fixture2.bin', is_tested=False)
    data = collector2.to_dict()
    assert data['summary']['coverage_percentage'] == 50.0, "Coverage should be 50%"
    print("  - Coverage percentage: PASSED")


def test_coverage_report():
    print("Testing CoverageReport...")
    import tempfile
    
    collector = CoverageCollector()
    collector.add_fixture('spider1', 'parse', 'fixture1.bin')
    collector.add_fixture('spider1', 'parse', 'fixture2.bin')
    collector.add_fixture('spider2', 'parse_item', 'fixture1.bin')
    
    with tempfile.TemporaryDirectory() as tmpdir:
        report = CoverageReport(collector, output_dir=tmpdir, threshold=80)
        json_path, html_path = report.generate()
        
        assert os.path.exists(json_path), "JSON report should be created"
        assert os.path.exists(html_path), "HTML report should be created"
        assert json_path.endswith('autounit_coverage.json'), "JSON filename should be correct"
        assert html_path.endswith('autounit_coverage.html'), "HTML filename should be correct"
        print("  - Report generation: PASSED")
        
        passed, coverage = report.check_threshold()
        assert coverage == 100.0, "Coverage should be 100%"
        assert passed, "Should pass threshold check"
        print("  - Threshold check: PASSED")


if __name__ == '__main__':
    print("=" * 50)
    print("Running feature tests...")
    print("=" * 50)
    
    test_api_sanitizer()
    test_cookie_sanitizer()
    test_pii_sanitizer()
    test_sanitizer_manager()
    test_coverage_collector()
    test_coverage_report()
    
    print("=" * 50)
    print("All tests PASSED!")
    print("=" * 50)
