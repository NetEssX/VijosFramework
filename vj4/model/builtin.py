import collections
import datetime
import itertools

from vj4 import constant
from vj4.util import options

# Privileges.
PRIV_NONE = 0
PRIV_SET_PRIV = 1 << 0
PRIV_USER_PROFILE = 1 << 2
PRIV_REGISTER_USER = 1 << 3
PRIV_VIEW_USER_SECRET = 1 << 14
PRIV_USER_SET_CHEAT = 1 << 20
PRIV_USER_SET_MEMORIAL_ACCOUNT = 1 << 22
PRIV_ADMIN = 1 << 21
PRIV_ALL = -1

Privilege = collections.namedtuple('Privilege',
                                    ['family', 'key', 'desc'])

PRIVS = [
    Privilege("priv_none", PRIV_NONE, "Basic privileges"),
    Privilege("priv_set_priv", PRIV_SET_PRIV, "Modifying User Privileges"),
    Privilege("priv_user_profile", PRIV_USER_PROFILE, "Use Profile"),
    Privilege("priv_register_user", PRIV_REGISTER_USER, "Register User"),
    Privilege("priv_view_user_secret", PRIV_VIEW_USER_SECRET, "View User Secret"),
    Privilege("priv_user_set_cheat", PRIV_USER_SET_CHEAT, "Cheater Manager"),
    Privilege("priv_user_set_memorial_account", PRIV_USER_SET_MEMORIAL_ACCOUNT, "Memorial Account Manager"),
    Privilege("priv_admin", PRIV_ADMIN, "Use Admin Dashboard"),
]

PRIVS_BY_FAMILY = collections.OrderedDict(
    (f, list(g)) for f, g in itertools.groupby(PRIVS, key=lambda p: p.family))
PRIVS_BY_KEY = collections.OrderedDict(zip((s.key for s in PRIVS), PRIVS))

DEFAULT_PRIV = PRIV_USER_PROFILE

# Footer extra HTMLs. Configure with the `footer_htmls` option (one HTML block
# per line); the default is a copyright line plus a "powered by" credit.
def get_footer_extra_htmls():
  if options.footer_htmls:
    return [html for html in options.footer_htmls.splitlines() if html.strip()]
  site_url = (options.site_url or options.url_prefix).rstrip('/')
  return [f'© 2026 <a target=”_blank“ href="{site_url}">{options.site_name}</a>',
          "Powered by <a target='_blank' href='https://github.com/NetEssX'>NetEssX</a>"]

# Users.
UID_SYSTEM = 0
UNAME_SYSTEM = 'NetEssX'
USER_SYSTEM = {
    '_id': UID_SYSTEM,
    'uname': UNAME_SYSTEM,
    'uname_lower': UNAME_SYSTEM.strip().lower(),
    'mail': '',
    'mail_lower': '',
    'salt': '',
    'hash': 'vj4|',
    'gender': constant.model.USER_GENDER_OTHER,
    'regat': datetime.datetime.utcfromtimestamp(0),
    'regip': '',
    'priv': PRIV_NONE,
    'loginat': datetime.datetime.utcnow(),
    'loginip': '',
    'gravatar': ''
}
UID_GUEST = 1
UNAME_GUEST = 'Guest'
USER_GUEST = {
    '_id': UID_GUEST,
    'uname': UNAME_GUEST,
    'uname_lower': UNAME_GUEST.strip().lower(),
    'mail': '',
    'mail_lower': '',
    'salt': '',
    'hash': 'vj4|',
    'gender': constant.model.USER_GENDER_OTHER,
    'regat': datetime.datetime.utcfromtimestamp(0),
    'regip': '',
    'priv': PRIV_REGISTER_USER,
    'loginat': datetime.datetime.utcnow(),
    'loginip': '',
    'gravatar': ''
}
USERS = [USER_SYSTEM, USER_GUEST]
