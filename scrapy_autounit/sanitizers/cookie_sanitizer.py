import re
from .base import BaseSanitizer


class CookieSanitizer(BaseSanitizer):
    """
    Sanitizer for HTTP cookies.
    Detects and redacts sensitive cookie values like session IDs and authentication tokens.
    """

    # Sensitive cookie names (case-insensitive)
    SENSITIVE_COOKIE_NAMES = [
        'session',
        'sessionid',
        'session_id',
        'phpsessid',
        'asp.net_sessionid',
        'jwt',
        'token',
        'auth',
        'auth_token',
        'access_token',
        'refresh_token',
        'csrf',
        'csrf_token',
        'xsrf',
        'xsrf_token',
        'sid',
        'ssid',
        'uid',
        'userid',
        'user_id',
        'pass',
        'password',
        'pwd',
        'secret',
        'api_key',
        'apikey',
        'api_secret',
        'private',
        'credential',
        'credentials',
    ]

    # Patterns for detecting sensitive cookie values
    VALUE_PATTERNS = [
        # JWT tokens
        r'eyJ[a-zA-Z0-9_-]*\.eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*',
        # Session IDs (long alphanumeric strings)
        r'^[a-f0-9]{32,64}$',
        r'^[a-zA-Z0-9]{32,64}$',
        # Base64 encoded data (potential tokens)
        r'^[A-Za-z0-9+/]{40,}={0,2}$',
    ]

    def __init__(self, placeholder=None, enabled=True, sensitive_names=None,
                 preserve_cookies=None):
        """
        Initialize the cookie sanitizer.

        Args:
            placeholder: String to replace sensitive values with
            enabled: Whether this sanitizer is enabled
            sensitive_names: Additional sensitive cookie names
            preserve_cookies: List of cookie names to never sanitize
        """
        super().__init__(placeholder, enabled)
        self.sensitive_names = set(self.SENSITIVE_COOKIE_NAMES)
        if sensitive_names:
            self.sensitive_names.update(name.lower() for name in sensitive_names)
        self.preserve_cookies = set(preserve_cookies or [])

    def sanitize(self, data):
        """
        Sanitize cookies in the data.

        Args:
            data: Data to sanitize (dict, string, or list)

        Returns:
            Sanitized data
        """
        if not self.enabled:
            return data

        if isinstance(data, dict):
            return self._sanitize_dict(data)
        elif isinstance(data, list):
            return self._sanitize_list(data)
        elif isinstance(data, str):
            return self._sanitize_cookie_string(data)
        elif isinstance(data, bytes):
            return self._sanitize_bytes(data)
        else:
            return data

    def _sanitize_dict(self, data):
        """Sanitize dictionary that may contain cookies."""
        result = {}
        for key, value in data.items():
            # Check if this looks like a cookies dict
            if isinstance(key, str):
                key_lower = key.lower()
                if key_lower in ['cookie', 'cookies', 'set-cookie', 'set_cookie']:
                    result[key] = self._sanitize_cookie_value(value)
                elif self._is_sensitive_cookie_name(key):
                    if key not in self.preserve_cookies:
                        result[key] = self.placeholder
                    else:
                        result[key] = value
                else:
                    result[key] = self.sanitize(value)
            else:
                result[key] = self.sanitize(value)
        return result

    def _sanitize_cookie_string(self, cookie_string):
        """
        Sanitize a cookie string (e.g., "sessionid=abc123; token=xyz789").

        Args:
            cookie_string: Cookie string to sanitize

        Returns:
            Sanitized cookie string
        """
        if not isinstance(cookie_string, str):
            return cookie_string

        # Handle empty or None
        if not cookie_string:
            return cookie_string

        cookies = []
        # Split by semicolon to get individual cookies
        for cookie in cookie_string.split(';'):
            cookie = cookie.strip()
            if not cookie:
                continue

            # Split by first equals sign
            if '=' in cookie:
                name, value = cookie.split('=', 1)
                name = name.strip()
                value = value.strip()

                if name in self.preserve_cookies:
                    cookies.append(f"{name}={value}")
                elif self._is_sensitive_cookie_name(name):
                    cookies.append(f"{name}={self.placeholder}")
                elif self._is_sensitive_value(value):
                    cookies.append(f"{name}={self.placeholder}")
                else:
                    cookies.append(f"{name}={value}")
            else:
                cookies.append(cookie)

        return '; '.join(cookies)

    def _sanitize_cookie_value(self, value):
        """
        Sanitize a cookie value which may be a string or dict.

        Args:
            value: Cookie value to sanitize

        Returns:
            Sanitized value
        """
        if isinstance(value, str):
            return self._sanitize_cookie_string(value)
        elif isinstance(value, dict):
            result = {}
            for name, val in value.items():
                if name in self.preserve_cookies:
                    result[name] = val
                elif self._is_sensitive_cookie_name(name):
                    result[name] = self.placeholder
                elif isinstance(val, str) and self._is_sensitive_value(val):
                    result[name] = self.placeholder
                else:
                    result[name] = val
            return result
        else:
            return self.sanitize(value)

    def _is_sensitive_cookie_name(self, name):
        """
        Check if a cookie name is sensitive.

        Args:
            name: Cookie name to check

        Returns:
            True if sensitive, False otherwise
        """
        if not isinstance(name, str):
            return False
        return name.lower() in self.sensitive_names

    def _is_sensitive_value(self, value):
        """
        Check if a cookie value looks sensitive (e.g., JWT, session ID).

        Args:
            value: Value to check

        Returns:
            True if sensitive, False otherwise
        """
        if not isinstance(value, str):
            return False

        for pattern in self.VALUE_PATTERNS:
            if re.match(pattern, value):
                return True
        return False

    def _sanitize_bytes(self, data):
        """Sanitize bytes data."""
        try:
            text = data.decode('utf-8')
            sanitized = self._sanitize_cookie_string(text)
            return sanitized.encode('utf-8')
        except (UnicodeDecodeError, AttributeError):
            return data
