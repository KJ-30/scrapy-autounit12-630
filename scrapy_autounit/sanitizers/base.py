import re
from abc import ABC, abstractmethod


class BaseSanitizer(ABC):
    """
    Base class for all data sanitizers.
    All sanitizers must inherit from this class.
    """

    # Default placeholder for sanitized values
    DEFAULT_PLACEHOLDER = '[REDACTED]'

    def __init__(self, placeholder=None, enabled=True):
        """
        Initialize the sanitizer.

        Args:
            placeholder: String to replace sensitive data with
            enabled: Whether this sanitizer is enabled
        """
        self.placeholder = placeholder or self.DEFAULT_PLACEHOLDER
        self.enabled = enabled

    @abstractmethod
    def sanitize(self, data):
        """
        Sanitize the given data.

        Args:
            data: Data to sanitize (can be dict, list, str, or any type)

        Returns:
            Sanitized data of the same type
        """
        pass

    def _sanitize_string(self, text):
        """
        Sanitize a string value. Override in subclasses for specific patterns.

        Args:
            text: String to sanitize

        Returns:
            Sanitized string
        """
        return text

    def _sanitize_dict(self, data):
        """
        Recursively sanitize a dictionary.

        Args:
            data: Dictionary to sanitize

        Returns:
            Sanitized dictionary
        """
        result = {}
        for key, value in data.items():
            # Sanitize the key if it's a string
            sanitized_key = self._sanitize_string(key) if isinstance(key, str) else key
            # Recursively sanitize the value
            result[sanitized_key] = self.sanitize(value)
        return result

    def _sanitize_list(self, data):
        """
        Recursively sanitize a list.

        Args:
            data: List to sanitize

        Returns:
            Sanitized list
        """
        return [self.sanitize(item) for item in data]

    def _sanitize_bytes(self, data):
        """
        Sanitize bytes data by converting to string, sanitizing, and converting back.

        Args:
            data: Bytes to sanitize

        Returns:
            Sanitized bytes
        """
        try:
            text = data.decode('utf-8')
            sanitized = self._sanitize_string(text)
            return sanitized.encode('utf-8')
        except (UnicodeDecodeError, AttributeError):
            return data

    def _match_patterns(self, text, patterns):
        """
        Check if text matches any of the given patterns.

        Args:
            text: String to check
            patterns: List of regex patterns

        Returns:
            True if any pattern matches, False otherwise
        """
        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False

    def _replace_pattern(self, text, pattern, replacement=None):
        """
        Replace matches of a pattern in text.

        Args:
            text: String to process
            pattern: Regex pattern to match
            replacement: Replacement string (defaults to self.placeholder)

        Returns:
            String with replacements
        """
        if replacement is None:
            replacement = self.placeholder
        return re.sub(pattern, replacement, text, flags=re.IGNORECASE)
