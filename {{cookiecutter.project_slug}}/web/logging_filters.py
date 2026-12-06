import logging


class IgnoreDisallowedHostFilter(logging.Filter):
    """
    Filter to ignore DisallowedHost errors from Django security.
    These are typically from bots/scanners with invalid Host headers.
    """
    def filter(self, record):
        # Return False to drop the record, True to keep it
        if record.name == 'django.security.DisallowedHost':
            return False
        
        # Also filter out the actual error messages
        if hasattr(record, 'exc_info') and record.exc_info:
            exc_type = record.exc_info[0]
            if exc_type and hasattr(exc_type, '__name__'):
                if exc_type.__name__ == 'DisallowedHost':
                    return False
        
        return True