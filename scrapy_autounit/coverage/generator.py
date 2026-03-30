import os
import sys
import time
import subprocess
from glob import glob
from collections import defaultdict

from ..utils import get_project_dir, get_base_path
from .report import CoverageReport


class CoverageGenerator:
    """
    Generates coverage reports for scrapy-autounit tests.
    """

    def __init__(self, settings=None, project_dir=None):
        self.settings = settings
        self.project_dir = project_dir or get_project_dir() or os.getcwd()
        self.base_path = get_base_path(settings) if settings else os.path.join(self.project_dir, 'autounit')
        self.tests_dir = os.path.join(self.base_path, 'tests')
        self.report = CoverageReport(project_dir=self.project_dir)
        self.threshold = self._get_threshold()

    def _get_threshold(self):
        """Get coverage threshold from settings."""
        if self.settings:
            return self.settings.getfloat('AUTOUNIT_COVERAGE_THRESHOLD', default=80.0)
        return 80.0

    def _get_all_fixtures(self):
        """Get all fixture files organized by spider and callback."""
        fixtures = defaultdict(lambda: defaultdict(list))

        if not os.path.isdir(self.tests_dir):
            return fixtures

        for spider_name in os.listdir(self.tests_dir):
            spider_path = os.path.join(self.tests_dir, spider_name)
            if not os.path.isdir(spider_path) or spider_name == '__pycache__':
                continue

            for callback_name in os.listdir(spider_path):
                callback_path = os.path.join(spider_path, callback_name)
                if not os.path.isdir(callback_path) or callback_name == '__pycache__':
                    continue

                fixture_pattern = os.path.join(callback_path, '*.bin')
                for fixture_path in glob(fixture_pattern):
                    fixture_name = os.path.basename(fixture_path)
                    fixtures[spider_name][callback_name].append({
                        'path': fixture_path,
                        'name': fixture_name
                    })

        return fixtures

    def _run_fixture_test(self, fixture_path):
        """
        Run a single fixture test and return the result.

        Returns:
            tuple: (status, duration, error_message)
            status: 'passed', 'failed', or 'error'
        """
        from ..player import Player

        start_time = time.time()
        try:
            player = Player.from_fixture(fixture_path)
            player.playback()
            duration = time.time() - start_time
            return 'passed', duration, None
        except AssertionError as e:
            duration = time.time() - start_time
            return 'failed', duration, str(e)
        except Exception as e:
            duration = time.time() - start_time
            return 'error', duration, str(e)

    def generate(self, spider=None, callback=None, output_dir=None):
        """
        Generate coverage report for autounit tests.

        Args:
            spider: Specific spider to generate report for (optional)
            callback: Specific callback to generate report for (optional)
            output_dir: Directory to save reports (optional)

        Returns:
            tuple: (json_path, html_path, summary)
        """
        if output_dir is None:
            output_dir = self.project_dir

        fixtures = self._get_all_fixtures()

        # Filter by spider if specified
        if spider:
            if spider not in fixtures:
                raise ValueError(f"No fixtures found for spider '{spider}'")
            fixtures = {spider: fixtures[spider]}

        start_time = time.time()
        total_fixtures = 0

        for spider_name, callbacks in fixtures.items():
            # Filter by callback if specified
            if callback:
                if callback not in callbacks:
                    raise ValueError(f"No fixtures found for callback '{callback}' in spider '{spider_name}'")
                callbacks = {callback: callbacks[callback]}

            for callback_name, fixture_list in callbacks.items():
                for fixture_info in fixture_list:
                    total_fixtures += 1
                    status, duration, error_msg = self._run_fixture_test(fixture_info['path'])
                    self.report.add_fixture_result(
                        spider_name=spider_name,
                        callback_name=callback_name,
                        fixture_name=fixture_info['name'],
                        status=status,
                        duration=duration,
                        error_msg=error_msg
                    )

        self.report.duration = time.time() - start_time

        # Save reports
        json_path = self.report.save_json(os.path.join(output_dir, 'autounit_coverage.json'))
        html_path = self.report.generate_html(os.path.join(output_dir, 'autounit_coverage.html'))

        summary = self.report.get_summary()

        return json_path, html_path, summary

    def check_threshold(self):
        """
        Check if coverage meets the threshold.

        Returns:
            tuple: (meets_threshold, coverage_percentage)
        """
        summary = self.report.get_summary()
        coverage = summary['coverage_percentage']
        return coverage >= self.threshold, coverage

    def get_summary(self):
        """Get the current coverage summary."""
        return self.report.get_summary()
