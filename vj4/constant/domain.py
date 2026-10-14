
"""
!!! WARNING !!!
This file is auto-generated. Don't edit directly,
otherwise it will be overwritten.
Run `npm run generate:constant` to update this file.
"""

import collections

__esModule = True

JOIN_EXPIRATION_KEEP_CURRENT = 0

JOIN_EXPIRATION_RANGE = collections.OrderedDict([
(0, "Keep current expiration"),
(3, "In 3 hours"),
(24, "In 1 day"),
(72, "In 3 days"),
(168, "In 1 week"),
(720, "In 1 month"),
(-1, "Never expire"),
])

JOIN_EXPIRATION_UNLIMITED = -1

JOIN_METHOD_ALL = 1

JOIN_METHOD_CODE = 2

JOIN_METHOD_NONE = 0

JOIN_METHOD_RANGE = collections.OrderedDict([
(0, "No user is allowed to join this domain"),
(1, "Any user is allowed to join this domain"),
(2, "Any user is allowed to join this domain with an invitation code"),
])

