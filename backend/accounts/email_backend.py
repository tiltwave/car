import os

from django.core.mail.backends.filebased import EmailBackend as FileEmailBackend


class EmailBackend(FileEmailBackend):
    """Development-only mailbox, separate from logs and private to the local user."""

    def open(self):
        if self.stream:
            return False
        os.makedirs(self.file_path, mode=0o700, exist_ok=True)
        os.chmod(self.file_path, 0o700)
        fd = os.open(self._get_filename(), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        self.stream = os.fdopen(fd, "ab")
        return True
