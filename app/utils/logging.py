import logging

class StringLogHandler(logging.Handler):
    """Captures log records into a string buffer."""
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(self.format(record))

    def get_log(self):
        return "\n".join(self.records)