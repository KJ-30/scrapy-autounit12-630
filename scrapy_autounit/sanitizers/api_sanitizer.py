import re
import json
from .base import BaseSanitizer


class APISanitizer(BaseSanitizer):
    """
    Sanitizer for API keys, tokens, and credentials.
    Detects and redacts various types of API credentials.
    """

    # Patterns for detecting API keys and tokens
    DEFAULT_PATTERNS = {
        'api_key': [
            r'(?i)(api[_-]?key\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
            r'(?i)(apikey\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
        ],
        'api_secret': [
            r'(?i)(api[_-]?secret\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
            r'(?i)(apisecret\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
        ],
        'bearer_token': [
            r'(?i)(bearer\s+)[a-zA-Z0-9_\-\.]{20,}',
            r'(?i)(authorization\s*[=:]\s*bearer\s+)[a-zA-Z0-9_\-\.]{20,}',
        ],
        'access_token': [
            r'(?i)(access[_-]?token\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
            r'(?i)(access_token\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
        ],
        'auth_token': [
            r'(?i)(auth[_-]?token\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
            r'(?i)(token\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{20,}["\']?',
        ],
        'private_key': [
            r'(?i)(private[_-]?key\s*[=:]\s*)["\']?[a-zA-Z0-9_\-/+]{32,}["\']?',
            r'-----BEGIN (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----[\s\S]*?-----END (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----',
        ],
        'aws_key': [
            r'(?i)(aws[_-]?access[_-]?key[_-]?id\s*[=:]\s*)["\']?AKIA[0-9A-Z]{16}["\']?',
            r'(?i)(aws[_-]?secret[_-]?access[_-]?key\s*[=:]\s*)["\']?[a-zA-Z0-9/+=]{40}["\']?',
        ],
        'github_token': [
            r'(?i)(github[_-]?token\s*[=:]\s*)["\']?gh[pousr]_[a-zA-Z0-9_]{36}["\']?',
            r'(?i)(gh[pousr]_[a-zA-Z0-9_]{36})',
        ],
        'slack_token': [
            r'(?i)(xox[baprs]-[0-9]{10,13}-[0-9]{10,13}[a-zA-Z0-9-]*)',
        ],
        'generic_secret': [
            r'(?i)(secret\s*[=:]\s*)["\']?[a-zA-Z0-9_\-]{16,}["\']?',
            r'(?i)(password\s*[=:]\s*)["\'][^"\']{8,}["\']?',
            r'(?i)(passwd\s*[=:]\s*)["\'][^"\']{8,}["\']?',
        ],
    }

    # Sensitive header names
    SENSITIVE_HEADERS = [
        'authorization',
        'x-api-key',
        'x-auth-token',
        'x-access-token',
        'api-key',
        'apikey',
        'x-api-secret',
        'x-auth-key',
    ]

    def __init__(self, placeholder=None, enabled=True, custom_patterns=None):
        """
        Initialize the API sanitizer.

        Args:
            placeholder: String to replace sensitive data with
            enabled: Whether this sanitizer is enabled
            custom_patterns: Additional regex patterns to match
        """
        super().__init__(placeholder, enabled)
        self.patterns = self.DEFAULT_PATTERNS.copy()
        if custom_patterns:
            self.patterns.update(custom_patterns)

    def sanitize(self, data):
        """
        Sanitize API keys and tokens in the data.

        Args:
            data: Data to sanitize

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
            return self._sanitize_string(data)
        elif isinstance(data, bytes):
            return self._sanitize_bytes(data)
        else:
            return data

    def _sanitize_dict(self, data):
        """Sanitize dictionary, checking keys for sensitive headers."""
        result = {}
        for key, value in data.items():
            # Check if key is a sensitive header
            if isinstance(key, str) and key.lower() in self.SENSITIVE_HEADERS:
                result[key] = self.placeholder
            else:
                # Recursively sanitize the value
                result[key] = self.sanitize(value)
        return result

    def _sanitize_string(self, text):
        """
        Sanitize API keys and tokens in a string.

        Args:
            text: String to sanitize

        Returns:
            Sanitized string
        """
        if not isinstance(text, str):
            return text

        result = text

        # Apply all patterns
        for pattern_type, patterns in self.patterns.items():
            for pattern in patterns:
                # Use a replacement that preserves the key/name part
                def replace_match(match):
                    # If the pattern has capturing groups, preserve the first group
                    if match.groups():
                        return match.group(1) + self.placeholder
                    return self.placeholder

                result = re.sub(pattern, replace_match, result)

        return result

    def _sanitize_bytes(self, data):
        """Sanitize bytes data."""
        try:
            text = data.decode('utf-8')
            sanitized = self._sanitize_string(text)
            return sanitized.encode('utf-8')
        except (UnicodeDecodeError, AttributeError):
            return data
