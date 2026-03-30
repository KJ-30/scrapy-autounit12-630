import re
from .base import BaseSanitizer


class APISanitizer(BaseSanitizer):
    API_KEY_PATTERNS = [
        re.compile(r'(?i)(api[_-]?key|apikey)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?'),
        re.compile(r'(?i)(secret[_-]?key|secretkey)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?'),
        re.compile(r'(?i)(access[_-]?token|accesstoken)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?'),
        re.compile(r'(?i)(auth[_-]?token|authtoken)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?'),
        re.compile(r'(?i)(bearer)\s+([a-zA-Z0-9_\-\.]{20,})'),
        re.compile(r'(?i)(token)\s*[=:]\s*["\']?([a-zA-Z0-9_\-]{20,})["\']?'),
        re.compile(r'sk-[a-zA-Z0-9]{20,}'),
        re.compile(r'xox[baprs]-[a-zA-Z0-9\-]{10,}'),
        re.compile(r'ghp_[a-zA-Z0-9]{36}'),
        re.compile(r'gho_[a-zA-Z0-9]{36}'),
        re.compile(r'github_pat_[a-zA-Z0-9_]{22,}'),
        re.compile(r'AKIA[0-9A-Z]{16}'),
        re.compile(r'(?i)aws[_-]?secret[_-]?access[_-]?key\s*[=:]\s*["\']?([a-zA-Z0-9/+=]{40})["\']?'),
    ]

    @property
    def name(self):
        return 'api'

    def sanitize(self, value):
        if not isinstance(value, str):
            return value

        result = value
        for pattern in self.API_KEY_PATTERNS:
            result = self._sanitize_pattern(result, pattern)
        return result

    def _sanitize_pattern(self, text, pattern):
        def replace_match(match):
            if len(match.groups()) > 0:
                groups = list(match.groups())
                for i, group in enumerate(groups):
                    if group and len(group) >= 20:
                        groups[i] = self._mask_partial(group, 4)
                return match.group(0).replace(match.group(1) if match.group(1) else '', groups[0] if groups else self.placeholder)
            return self.placeholder

        return pattern.sub(replace_match, text)

    def sanitize_dict(self, data):
        if not isinstance(data, dict):
            return data

        result = {}
        sensitive_keys = [
            'api_key', 'apikey', 'api-key',
            'secret_key', 'secretkey', 'secret-key',
            'access_token', 'accesstoken', 'access-token',
            'auth_token', 'authtoken', 'auth-token',
            'token', 'bearer', 'authorization',
            'api_secret', 'apisecret', 'api-secret',
            'private_key', 'privatekey', 'private-key',
        ]

        for key, value in data.items():
            key_lower = key.lower().replace('-', '_').replace('-', '')
            if key_lower in sensitive_keys:
                if isinstance(value, str):
                    result[key] = self._mask_partial(value, 4)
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
