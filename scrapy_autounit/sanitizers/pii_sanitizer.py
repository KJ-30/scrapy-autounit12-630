import re
from .base import BaseSanitizer


class PIISanitizer(BaseSanitizer):
    """
    Sanitizer for Personally Identifiable Information (PII).
    Detects and redacts sensitive personal data.
    """

    # Patterns for detecting PII
    DEFAULT_PATTERNS = {
        'email': [
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        ],
        'phone': [
            # US phone numbers
            r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b',
            # International format
            r'\+?[0-9]{1,3}[-.\s]?\(?[0-9]{1,4}\)?[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,9}',
        ],
        'ssn': [
            # US Social Security Numbers
            r'\b\d{3}[-.\s]?\d{2}[-.\s]?\d{4}\b',
        ],
        'credit_card': [
            # Credit card numbers (with or without spaces/hyphens)
            r'\b(?:\d{4}[-.\s]?){3}\d{4}\b',
            r'\b\d{15,16}\b',
        ],
        'ip_address': [
            # IPv4
            r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b',
        ],
        'date_of_birth': [
            # Various date formats
            r'\b(?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])[/-](?:19|20)\d{2}\b',
            r'\b(?:19|20)\d{2}[/-](?:0?[1-9]|1[0-2])[/-](?:0?[1-9]|[12]\d|3[01])\b',
        ],
    }

    # Field names that typically contain PII
    PII_FIELD_NAMES = [
        'email',
        'email_address',
        'mail',
        'e_mail',
        'phone',
        'phone_number',
        'tel',
        'telephone',
        'mobile',
        'cell',
        'ssn',
        'social_security',
        'social_security_number',
        'dob',
        'date_of_birth',
        'birth_date',
        'birthdate',
        'address',
        'street',
        'street_address',
        'city',
        'zip',
        'zipcode',
        'postal_code',
        'name',
        'first_name',
        'last_name',
        'full_name',
        'username',
        'user_name',
        'credit_card',
        'card_number',
        'cc_number',
        'ip_address',
        'ip',
        'user_agent',
        'fingerprint',
    ]

    # Placeholders for different PII types
    TYPE_PLACEHOLDERS = {
        'email': '[EMAIL_REDACTED]',
        'phone': '[PHONE_REDACTED]',
        'ssn': '[SSN_REDACTED]',
        'credit_card': '[CARD_REDACTED]',
        'ip_address': '[IP_REDACTED]',
        'date_of_birth': '[DOB_REDACTED]',
        'default': '[PII_REDACTED]',
    }

    def __init__(self, placeholder=None, enabled=True, custom_patterns=None,
                 preserve_fields=None, use_type_placeholders=True):
        """
        Initialize the PII sanitizer.

        Args:
            placeholder: Default string to replace PII with
            enabled: Whether this sanitizer is enabled
            custom_patterns: Additional regex patterns to match
            preserve_fields: List of field names to never sanitize
            use_type_placeholders: Use type-specific placeholders
        """
        super().__init__(placeholder, enabled)
        self.patterns = self.DEFAULT_PATTERNS.copy()
        if custom_patterns:
            self.patterns.update(custom_patterns)
        self.pii_field_names = set(self.PII_FIELD_NAMES)
        self.preserve_fields = set(preserve_fields or [])
        self.use_type_placeholders = use_type_placeholders

    def sanitize(self, data):
        """
        Sanitize PII in the data.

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
        """Sanitize dictionary, checking keys for PII field names."""
        result = {}
        for key, value in data.items():
            if isinstance(key, str):
                key_lower = key.lower()
                if key_lower in self.preserve_fields:
                    result[key] = value
                elif key_lower in self.pii_field_names:
                    # Use type-specific placeholder if available
                    placeholder = self._get_placeholder_for_field(key_lower)
                    result[key] = placeholder
                else:
                    result[key] = self.sanitize(value)
            else:
                result[key] = self.sanitize(value)
        return result

    def _sanitize_string(self, text):
        """
        Sanitize PII patterns in a string.

        Args:
            text: String to sanitize

        Returns:
            Sanitized string
        """
        if not isinstance(text, str):
            return text

        result = text

        for pii_type, patterns in self.patterns.items():
            placeholder = self._get_placeholder(pii_type)
            for pattern in patterns:
                result = re.sub(pattern, placeholder, result)

        return result

    def _get_placeholder(self, pii_type):
        """Get the appropriate placeholder for a PII type."""
        if not self.use_type_placeholders:
            return self.placeholder
        return self.TYPE_PLACEHOLDERS.get(pii_type, self.placeholder)

    def _get_placeholder_for_field(self, field_name):
        """Get the appropriate placeholder for a field name."""
        if not self.use_type_placeholders:
            return self.placeholder

        field_mapping = {
            'email': 'email',
            'email_address': 'email',
            'mail': 'email',
            'e_mail': 'email',
            'phone': 'phone',
            'phone_number': 'phone',
            'tel': 'phone',
            'telephone': 'phone',
            'mobile': 'phone',
            'cell': 'phone',
            'ssn': 'ssn',
            'social_security': 'ssn',
            'social_security_number': 'ssn',
            'dob': 'date_of_birth',
            'date_of_birth': 'date_of_birth',
            'birth_date': 'date_of_birth',
            'birthdate': 'date_of_birth',
            'credit_card': 'credit_card',
            'card_number': 'credit_card',
            'cc_number': 'credit_card',
            'ip_address': 'ip_address',
            'ip': 'ip_address',
        }

        pii_type = field_mapping.get(field_name, 'default')
        return self.TYPE_PLACEHOLDERS.get(pii_type, self.placeholder)

    def _sanitize_bytes(self, data):
        """Sanitize bytes data."""
        try:
            text = data.decode('utf-8')
            sanitized = self._sanitize_string(text)
            return sanitized.encode('utf-8')
        except (UnicodeDecodeError, AttributeError):
            return data

    def add_pattern(self, name, patterns):
        """
        Add a custom PII pattern.

        Args:
            name: Name for the pattern type
            patterns: List of regex patterns
        """
        self.patterns[name] = patterns if isinstance(patterns, list) else [patterns]

    def add_pii_field(self, field_name):
        """
        Add a field name to the PII list.

        Args:
            field_name: Field name to treat as PII
        """
        self.pii_field_names.add(field_name.lower())
