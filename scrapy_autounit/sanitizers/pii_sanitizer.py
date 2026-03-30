import re
from .base import BaseSanitizer


class PIISanitizer(BaseSanitizer):
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    PHONE_PATTERNS = [
        re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'),
        re.compile(r'\b\(\d{3}\)\s*\d{3}[-.]?\d{4}\b'),
        re.compile(r'\b\+?\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3,4}[-.\s]?\d{4}\b'),
    ]
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    CREDIT_CARD_PATTERNS = [
        re.compile(r'\b4[0-9]{12}(?:[0-9]{3})?\b'),
        re.compile(r'\b5[1-5][0-9]{14}\b'),
        re.compile(r'\b3[47][0-9]{13}\b'),
        re.compile(r'\b6(?:011|5[0-9]{2})[0-9]{12}\b'),
    ]
    IP_PATTERN = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')

    SENSITIVE_KEYS = [
        'email', 'e-mail', 'mail',
        'phone', 'telephone', 'mobile', 'cell',
        'ssn', 'social_security', 'social-security',
        'credit_card', 'creditcard', 'card_number', 'cardnumber',
        'address', 'street', 'city', 'zipcode', 'zip', 'postal',
        'name', 'firstname', 'lastname', 'fullname', 'full_name',
        'password', 'passwd', 'pwd',
        'username', 'user', 'login',
        'ip', 'ip_address',
        'birthday', 'birthdate', 'dob', 'date_of_birth',
    ]

    @property
    def name(self):
        return 'pii'

    def sanitize(self, value):
        if not isinstance(value, str):
            return value

        result = value
        result = self._sanitize_emails(result)
        result = self._sanitize_phones(result)
        result = self._sanitize_ssn(result)
        result = self._sanitize_credit_cards(result)
        result = self._sanitize_ips(result)

        return result

    def _sanitize_emails(self, text):
        def mask_email(match):
            email = match.group(0)
            parts = email.split('@')
            if len(parts) == 2:
                local = parts[0]
                domain = parts[1]
                if len(local) > 2:
                    masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
                else:
                    masked_local = '*' * len(local)
                return '{}@{}'.format(masked_local, domain)
            return self.placeholder

        return self.EMAIL_PATTERN.sub(mask_email, text)

    def _sanitize_phones(self, text):
        def mask_phone(match):
            phone = match.group(0)
            digits = re.sub(r'\D', '', phone)
            if len(digits) >= 10:
                return re.sub(r'\d', '*', phone)
            return phone

        result = text
        for pattern in self.PHONE_PATTERNS:
            result = pattern.sub(mask_phone, result)
        return result

    def _sanitize_ssn(self, text):
        return self.SSN_PATTERN.sub('***-**-****', text)

    def _sanitize_credit_cards(self, text):
        def mask_cc(match):
            cc = match.group(0)
            return cc[:4] + '*' * (len(cc) - 8) + cc[-4:] if len(cc) > 8 else self.placeholder

        result = text
        for pattern in self.CREDIT_CARD_PATTERNS:
            result = pattern.sub(mask_cc, result)
        return result

    def _sanitize_ips(self, text):
        def mask_ip(match):
            ip = match.group(0)
            parts = ip.split('.')
            if len(parts) == 4:
                return '{}.***.***.{}'.format(parts[0], parts[3])
            return self.placeholder

        return self.IP_PATTERN.sub(mask_ip, text)

    def sanitize_dict(self, data):
        if not isinstance(data, dict):
            return data

        result = {}
        for key, value in data.items():
            key_lower = key.lower().replace('-', '_').replace(' ', '_') if isinstance(key, str) else str(key).lower()
            is_sensitive = any(sensitive in key_lower for sensitive in self.SENSITIVE_KEYS)

            if is_sensitive:
                if isinstance(value, str):
                    if 'email' in key_lower:
                        result[key] = self._sanitize_emails(value)
                    elif 'phone' in key_lower or 'mobile' in key_lower or 'cell' in key_lower:
                        result[key] = self._sanitize_phones(value)
                    elif 'ip' in key_lower:
                        result[key] = self._sanitize_ips(value)
                    else:
                        result[key] = self._mask_partial(value, 2)
                elif isinstance(value, dict):
                    result[key] = self.sanitize_dict(value)
                else:
                    result[key] = self.placeholder
            elif isinstance(value, dict):
                result[key] = self.sanitize_dict(value)
            elif isinstance(value, list):
                result[key] = [self.sanitize_dict(item) if isinstance(item, dict) else self.sanitize(item) if isinstance(item, str) else item for item in value]
            elif isinstance(value, str):
                result[key] = self.sanitize(value)
            else:
                result[key] = value

        return result
