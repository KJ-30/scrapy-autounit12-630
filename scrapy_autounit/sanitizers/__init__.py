import re
from abc import ABC, abstractmethod


class BaseSanitizer(ABC):
    """Base class for all sanitizers"""

    def __init__(self, settings):
        self.settings = settings
        self.enabled = self._is_enabled()
        self.mask = settings.get('AUTOUNIT_SANITIZE_MASK', '********')

    @abstractmethod
    def _is_enabled(self):
        """Check if this sanitizer is enabled in settings"""
        pass

    @abstractmethod
    def sanitize(self, data):
        """Sanitize the given data"""
        pass

    def _sanitize_dict(self, data, patterns, mask_func=None):
        """Helper to sanitize dictionary values matching patterns"""
        if not isinstance(data, dict):
            return data

        result = data.copy()
        for key, value in result.items():
            if isinstance(value, dict):
                result[key] = self._sanitize_dict(value, patterns, mask_func)
            elif isinstance(value, list):
                result[key] = [self._sanitize_dict(item, patterns, mask_func) if isinstance(item, dict) else item for item in value]
            elif isinstance(value, (str, bytes)):
                str_value = value.decode('utf-8') if isinstance(value, bytes) else value
                for pattern in patterns:
                    if re.search(pattern, str(key), re.IGNORECASE) or re.search(pattern, str_value, re.IGNORECASE):
                        if mask_func:
                            result[key] = mask_func(str_value)
                        else:
                            result[key] = self.mask
                        break
        return result


class APISanitizer(BaseSanitizer):
    """Sanitizer for API keys and secrets"""

    API_PATTERNS = [
        r'api[_-]?key',
        r'apikey',
        r'secret',
        r'token',
        r'auth[_-]?token',
        r'authtoken',
        r'access[_-]?token',
        r'accesstoken',
        r'bearer',
        r'client[_-]?secret',
        r'clientsecret',
        r'private[_-]?key',
        r'privatekey',
        r'passwd',
        r'password',
    ]

    def _is_enabled(self):
        rules = self.settings.getlist('AUTOUNIT_SANITIZE_RULES', [])
        return 'api' in rules or '*' in rules

    def sanitize(self, data):
        if not self.enabled:
            return data
        return self._sanitize_dict(data, self.API_PATTERNS)


class CookieSanitizer(BaseSanitizer):
    """Sanitizer for sensitive cookie values"""

    COOKIE_PATTERNS = [
        r'session',
        r'cookie',
        r'csrf',
        r'xsrf',
        r'sess',
        r'auth',
        r'jwt',
    ]

    def _is_enabled(self):
        rules = self.settings.getlist('AUTOUNIT_SANITIZE_RULES', [])
        return 'cookie' in rules or '*' in rules

    def sanitize(self, data):
        if not self.enabled:
            return data

        # Handle cookies in headers
        if isinstance(data, dict) and 'headers' in data:
            headers = data['headers']
            if isinstance(headers, dict):
                # Sanitize Cookie header
                for header_key in list(headers.keys()):
                    if header_key.lower() in ('cookie', 'set-cookie', 'set-cookie2'):
                        headers[header_key] = self._sanitize_cookie_header(headers[header_key])

        return self._sanitize_dict(data, self.COOKIE_PATTERNS)

    def _sanitize_cookie_header(self, cookie_value):
        """Sanitize sensitive values in Cookie header"""
        if not isinstance(cookie_value, str):
            return cookie_value

        cookies = cookie_value.split(';')
        sanitized = []
        for cookie in cookies:
            if '=' in cookie:
                name, value = cookie.strip().split('=', 1)
                if any(re.search(pattern, name, re.IGNORECASE) for pattern in self.COOKIE_PATTERNS):
                    sanitized.append(f"{name.strip()}={self.mask}")
                else:
                    sanitized.append(cookie.strip())
            else:
                sanitized.append(cookie.strip())
        return '; '.join(sanitized)


class PIISanitizer(BaseSanitizer):
    """Sanitizer for personally identifiable information"""

    PII_PATTERNS = [
        r'email',
        r'phone',
        r'telephone',
        r'mobile',
        r'ssn',
        r'social[_-]?security',
        r'credit[_-]?card',
        r'ccard',
        r'card[_-]?number',
        r'cardnumber',
        r'address',
        r'ip[_-]?address',
        r'ipaddress',
        r'zip[_-]?code',
        r'zipcode',
        r'postal[_-]?code',
        r'postalcode',
    ]

    EMAIL_REGEX = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    PHONE_REGEX = r'(\+?\d{1,3}[-.\s]?)?(\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}'

    def _is_enabled(self):
        rules = self.settings.getlist('AUTOUNIT_SANITIZE_RULES', [])
        return 'pii' in rules or '*' in rules

    def sanitize(self, data):
        if not self.enabled:
            return data

        # Sanitize patterns in strings
        if isinstance(data, str):
            return self._sanitize_string(data)
        elif isinstance(data, bytes):
            return self._sanitize_string(data.decode('utf-8')).encode('utf-8')
        elif isinstance(data, dict):
            return self._sanitize_dict(data, self.PII_PATTERNS, self._sanitize_string)
        elif isinstance(data, list):
            return [self.sanitize(item) for item in data]
        return data

    def _sanitize_string(self, text):
        """Sanitize PII patterns in string content"""
        if not isinstance(text, str):
            return text

        # Sanitize emails
        text = re.sub(self.EMAIL_REGEX, self.mask, text)

        # Sanitize phone numbers (simple pattern)
        text = re.sub(self.PHONE_REGEX, self.mask, text)

        return text


class SanitizerPipeline:
    """Pipeline to apply multiple sanitizers"""

    SANITIZER_CLASSES = [APISanitizer, CookieSanitizer, PIISanitizer]

    def __init__(self, settings):
        self.settings = settings
        self.sanitizers = [cls(settings) for cls in self.SANITIZER_CLASSES]

    def sanitize(self, data):
        """Apply all enabled sanitizers to the data"""
        for sanitizer in self.sanitizers:
            if sanitizer.enabled:
                data = sanitizer.sanitize(data)
        return data

    def sanitize_cassette(self, cassette):
        """Sanitize all sensitive data in a cassette"""
        if not self.settings.getbool('AUTOUNIT_SANITIZE_ENABLED', False):
            return cassette

        # Sanitize request
        if hasattr(cassette, 'request'):
            cassette.request = self.sanitize(cassette.request)

        # Sanitize response
        if hasattr(cassette, 'response'):
            cassette.response = self.sanitize(cassette.response)

        # Sanitize output data
        if hasattr(cassette, 'output_data'):
            cassette.output_data = self.sanitize(cassette.output_data)

        # Sanitize spider attributes
        if hasattr(cassette, 'init_attrs'):
            cassette.init_attrs = self.sanitize(cassette.init_attrs)
        if hasattr(cassette, 'input_attrs'):
            cassette.input_attrs = self.sanitize(cassette.input_attrs)
        if hasattr(cassette, 'output_attrs'):
            cassette.output_attrs = self.sanitize(cassette.output_attrs)

        # Sanitize included settings
        if hasattr(cassette, 'included_settings'):
            cassette.included_settings = self.sanitize(cassette.included_settings)

        return cassette
