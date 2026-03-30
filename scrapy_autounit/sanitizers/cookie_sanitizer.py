import re
from .base import BaseSanitizer


class CookieSanitizer(BaseSanitizer):
    SENSITIVE_COOKIE_NAMES = [
        'session', 'sess', 'sessionid', 'session_id',
        'token', 'auth', 'authorization', 'access_token',
        'refresh_token', 'csrf', 'xsrf', 'jwt',
        'remember_me', 'remember', 'login', 'user',
        'sid', 'phpsessid', 'jsessionid', 'asp.net_sessionid',
    ]

    @property
    def name(self):
        return 'cookie'

    def sanitize(self, value):
        if not isinstance(value, str):
            return value

        if '=' in value:
            return self._sanitize_cookie_string(value)
        return self._mask_partial(value, 4)

    def _sanitize_cookie_string(self, cookie_string):
        cookies = []
        for part in cookie_string.split(';'):
            part = part.strip()
            if '=' in part:
                name, _, val = part.partition('=')
                name = name.strip()
                val = val.strip()
                if self._is_sensitive_cookie(name):
                    val = self._mask_partial(val, 4)
                cookies.append('{}={}'.format(name, val))
            else:
                cookies.append(part)
        return '; '.join(cookies)

    def _is_sensitive_cookie(self, name):
        name_lower = name.lower().replace('-', '_')
        for sensitive in self.SENSITIVE_COOKIE_NAMES:
            if sensitive in name_lower:
                return True
        return False

    def sanitize_dict(self, data):
        if not isinstance(data, dict):
            return data

        result = {}
        for key, value in data.items():
            if self._is_sensitive_cookie(key):
                if isinstance(value, str):
                    result[key] = self._mask_partial(value, 4)
                else:
                    result[key] = self.placeholder
            elif isinstance(value, dict):
                result[key] = self.sanitize_dict(value)
            elif isinstance(value, str):
                result[key] = self.sanitize(value)
            else:
                result[key] = value

        return result

    def sanitize_headers(self, headers):
        if not isinstance(headers, dict):
            return headers

        result = {}
        for key, value in headers.items():
            key_lower = key.lower() if isinstance(key, str) else key
            if key_lower == 'cookie' or key_lower == b'cookie':
                if isinstance(value, (list, tuple)):
                    result[key] = [self.sanitize(v) if isinstance(v, str) else v for v in value]
                elif isinstance(value, str):
                    result[key] = self.sanitize(value)
                elif isinstance(value, bytes):
                    result[key] = self.sanitize(value.decode('utf-8', errors='ignore')).encode('utf-8')
                else:
                    result[key] = value
            elif key_lower == 'set-cookie' or key_lower == b'set-cookie':
                if isinstance(value, (list, tuple)):
                    result[key] = [self.sanitize(v) if isinstance(v, str) else v for v in value]
                elif isinstance(value, str):
                    result[key] = self.sanitize(value)
                else:
                    result[key] = value
            else:
                result[key] = value

        return result
