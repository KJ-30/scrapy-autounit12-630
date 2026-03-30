import copy
from .base import BaseSanitizer
from .api_sanitizer import APISanitizer
from .cookie_sanitizer import CookieSanitizer
from .pii_sanitizer import PIISanitizer


class SanitizerManager:
    DEFAULT_RULES = ['api', 'cookie', 'pii']

    def __init__(self, rules=None):
        self.rules = rules or self.DEFAULT_RULES
        self.sanitizers = {}
        self._init_sanitizers()

    def _init_sanitizers(self):
        sanitizer_classes = {
            'api': APISanitizer,
            'cookie': CookieSanitizer,
            'pii': PIISanitizer,
        }

        for rule in self.rules:
            if rule in sanitizer_classes:
                self.sanitizers[rule] = sanitizer_classes[rule]()

    def sanitize(self, data):
        if not self.sanitizers:
            return data

        result = copy.deepcopy(data)

        for sanitizer in self.sanitizers.values():
            result = self._apply_sanitizer(result, sanitizer)

        return result

    def _apply_sanitizer(self, data, sanitizer):
        if isinstance(data, dict):
            return self._sanitize_dict(data, sanitizer)
        elif isinstance(data, list):
            return [self._apply_sanitizer(item, sanitizer) for item in data]
        elif isinstance(data, str):
            return sanitizer.sanitize(data)
        else:
            return data

    def _sanitize_dict(self, data, sanitizer):
        result = {}

        for key, value in data.items():
            if isinstance(value, dict):
                result[key] = self._sanitize_dict(value, sanitizer)
            elif isinstance(value, list):
                result[key] = [self._apply_sanitizer(item, sanitizer) for item in value]
            elif isinstance(value, str):
                result[key] = sanitizer.sanitize(value)
            else:
                result[key] = value

        if hasattr(sanitizer, 'sanitize_dict'):
            result = sanitizer.sanitize_dict(result)

        if hasattr(sanitizer, 'sanitize_headers'):
            if 'headers' in result:
                result['headers'] = sanitizer.sanitize_headers(result['headers'])

        return result

    def add_sanitizer(self, sanitizer):
        if isinstance(sanitizer, BaseSanitizer):
            self.sanitizers[sanitizer.name] = sanitizer
        else:
            raise ValueError('Sanitizer must be an instance of BaseSanitizer')

    def remove_sanitizer(self, name):
        self.sanitizers.pop(name, None)

    def get_active_rules(self):
        return list(self.sanitizers.keys())
