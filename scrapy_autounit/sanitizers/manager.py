import os
from .api_sanitizer import APISanitizer
from .cookie_sanitizer import CookieSanitizer
from .pii_sanitizer import PIISanitizer


class SanitizerManager:
    """
    Manages all data sanitizers and applies them to fixtures.
    This is the main entry point for sanitization functionality.
    """

    # Default sanitizer classes
    DEFAULT_SANITIZERS = {
        'api': APISanitizer,
        'cookie': CookieSanitizer,
        'pii': PIISanitizer,
    }

    def __init__(self, settings=None):
        """
        Initialize the sanitizer manager.

        Args:
            settings: Scrapy settings object
        """
        self.settings = settings
        self.sanitizers = {}
        self.enabled = True
        self._load_settings()
        self._initialize_sanitizers()

    def _load_settings(self):
        """Load sanitizer settings from Scrapy settings."""
        if self.settings:
            # Check if sanitization is enabled
            self.enabled = self.settings.getbool('AUTOUNIT_SANITIZE_ENABLED', True)

            # Load custom rules configuration
            self.rules_config = self.settings.getdict('AUTOUNIT_SANITIZE_RULES', {})
        else:
            self.rules_config = {}

    def _initialize_sanitizers(self):
        """Initialize all enabled sanitizers."""
        for name, sanitizer_class in self.DEFAULT_SANITIZERS.items():
            # Check if this sanitizer is configured
            config = self.rules_config.get(name, {})
            enabled = config.get('enabled', True)

            if enabled:
                # Create sanitizer with custom configuration
                placeholder = config.get('placeholder')
                custom_config = {k: v for k, v in config.items()
                               if k not in ['enabled', 'placeholder']}

                try:
                    self.sanitizers[name] = sanitizer_class(
                        placeholder=placeholder,
                        enabled=True,
                        **custom_config
                    )
                except TypeError:
                    # If sanitizer doesn't accept certain config, try without
                    self.sanitizers[name] = sanitizer_class(
                        placeholder=placeholder,
                        enabled=True
                    )

    def sanitize(self, data):
        """
        Apply all enabled sanitizers to the data.

        Args:
            data: Data to sanitize

        Returns:
            Sanitized data
        """
        if not self.enabled or not self.sanitizers:
            return data

        result = data
        for sanitizer in self.sanitizers.values():
            result = sanitizer.sanitize(result)

        return result

    def sanitize_cassette(self, cassette):
        """
        Sanitize a cassette object before saving.

        Args:
            cassette: Cassette object to sanitize

        Returns:
            Sanitized cassette
        """
        if not self.enabled or not self.sanitizers:
            return cassette

        # Sanitize request data
        if cassette.request:
            cassette.request = self._sanitize_request(cassette.request)

        # Sanitize response data
        if cassette.response:
            cassette.response = self._sanitize_response(cassette.response)

        # Sanitize spider attributes
        if cassette.init_attrs:
            cassette.init_attrs = self.sanitize(cassette.init_attrs)

        if cassette.input_attrs:
            cassette.input_attrs = self.sanitize(cassette.input_attrs)

        if cassette.output_attrs:
            cassette.output_attrs = self.sanitize(cassette.output_attrs)

        # Sanitize output data
        if cassette.output_data:
            cassette.output_data = self.sanitize(cassette.output_data)

        return cassette

    def _sanitize_request(self, request):
        """Sanitize request data."""
        if not isinstance(request, dict):
            return request

        sanitized = dict(request)

        # Sanitize headers
        if 'headers' in sanitized:
            sanitized['headers'] = self.sanitize(sanitized['headers'])

        # Sanitize URL (may contain API keys in query params)
        if 'url' in sanitized:
            sanitized['url'] = self._sanitize_url(sanitized['url'])

        # Sanitize body
        if 'body' in sanitized:
            sanitized['body'] = self.sanitize(sanitized['body'])

        # Sanitize cookies
        if 'cookies' in sanitized:
            sanitized['cookies'] = self.sanitize(sanitized['cookies'])

        # Sanitize meta
        if 'meta' in sanitized:
            sanitized['meta'] = self.sanitize(sanitized['meta'])

        return sanitized

    def _sanitize_response(self, response):
        """Sanitize response data."""
        if not isinstance(response, dict):
            return response

        sanitized = dict(response)

        # Sanitize headers
        if 'headers' in sanitized:
            sanitized['headers'] = self.sanitize(sanitized['headers'])

        # Sanitize body
        if 'body' in sanitized:
            sanitized['body'] = self.sanitize(sanitized['body'])

        # Sanitize cookies
        if 'cookies' in sanitized:
            sanitized['cookies'] = self.sanitize(sanitized['cookies'])

        return sanitized

    def _sanitize_url(self, url):
        """
        Sanitize URL by removing sensitive query parameters.

        Args:
            url: URL string to sanitize

        Returns:
            Sanitized URL
        """
        if not isinstance(url, str):
            return url

        # Sensitive query parameter names
        sensitive_params = [
            'api_key', 'apikey', 'api-key',
            'token', 'access_token', 'auth_token',
            'secret', 'api_secret', 'client_secret',
            'password', 'passwd', 'pwd',
            'key', 'private_key',
        ]

        try:
            from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

            parsed = urlparse(url)

            if not parsed.query:
                return url

            # Parse query parameters
            params = parse_qs(parsed.query, keep_blank_values=True)

            # Sanitize sensitive parameters
            sanitized_params = {}
            for key, values in params.items():
                if key.lower() in sensitive_params:
                    sanitized_params[key] = [self.sanitizers.get('api', APISanitizer()).placeholder]
                else:
                    sanitized_params[key] = values

            # Rebuild query string
            new_query = urlencode(sanitized_params, doseq=True)

            # Rebuild URL
            return urlunparse((
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                new_query,
                parsed.fragment
            ))

        except Exception:
            # If URL parsing fails, return original URL
            return url

    def add_sanitizer(self, name, sanitizer):
        """
        Add a custom sanitizer.

        Args:
            name: Name for the sanitizer
            sanitizer: Sanitizer instance
        """
        self.sanitizers[name] = sanitizer

    def remove_sanitizer(self, name):
        """
        Remove a sanitizer.

        Args:
            name: Name of the sanitizer to remove
        """
        self.sanitizers.pop(name, None)

    def enable(self):
        """Enable sanitization."""
        self.enabled = True

    def disable(self):
        """Disable sanitization."""
        self.enabled = False

    @classmethod
    def from_settings(cls, settings):
        """
        Create a SanitizerManager from Scrapy settings.

        Args:
            settings: Scrapy settings object

        Returns:
            SanitizerManager instance
        """
        return cls(settings)
