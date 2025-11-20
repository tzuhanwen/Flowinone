from .orchestrator import EagleAPI
from ..errors import EagleError
from .search import SearchPayload

__all__ = ["EagleAPI", "EagleError", "SearchPayload"]


### EAPLE API documents url:
### https://api.eagle.cool/

# /api/item/info
# /api/item/thumbnail
# /api/item/list   //////用這個filter出folder的問題  //////OPK
