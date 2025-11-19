from .eagle_api import EagleAPI
from .folder import get_folders

class Eagle:

    def __init__(self, hostname: str) -> None:
        self.api = EagleAPI()

    def get_folders(self):
        return get_folders(self.api)