import re
import hashlib
from abc import ABC, abstractmethod


class BaseSanitizer(ABC):
    def __init__(self, placeholder='***REDACTED***'):
        self.placeholder = placeholder

    @property
    @abstractmethod
    def name(self):
        pass

    @abstractmethod
    def sanitize(self, value):
        pass

    def _hash_value(self, value, salt='autounit'):
        if not isinstance(value, str):
            value = str(value)
        combined = '{}{}'.format(salt, value)
        return hashlib.sha256(combined.encode()).hexdigest()[:8]

    def _mask_partial(self, value, visible_chars=4):
        if not isinstance(value, str):
            value = str(value)
        if len(value) <= visible_chars:
            return self.placeholder
        return value[:visible_chars] + '*' * (len(value) - visible_chars)
