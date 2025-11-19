from .orchestrator import EagleAPI
from ..errors import EagleError

eagle_api = EagleAPI()

__all__ = ["EagleError", "eagle_api"]


### EAPLE API documents url:
### https://api.eagle.cool/

# /api/item/info
# /api/item/thumbnail
# /api/item/list   //////用這個filter出folder的問題  //////OPK
