"""Offline tests for the framework's request-level behavior.

These tests deliberately avoid MongoDB and RabbitMQ: they cover the paths a
stateless site (``use_db=False``) and the pure helpers can exercise, plus the
small, easy-to-regress parsing/security fixes.
"""
import asyncio
import os
import runpy
import tempfile
import types
import unittest
from unittest import mock

from aiohttp.test_utils import TestClient, TestServer

from vj4 import app
from vj4 import error
from vj4.handler import base
from vj4.handler import oauthclient
from vj4.model import builtin
from vj4.model import token
from vj4.util import options
from vj4.util import tools
import vj4.model.user as user_module


class _Dummy(object):
  pass


@base.sanitize
def _sanitize_target(self, *, flag: bool, count: int):
  return flag, count


class SanitizeTest(unittest.TestCase):
  def test_bool_spellings(self):
    for value in ('1', 'true', 'TRUE', 'yes', 'on'):
      self.assertIs(_sanitize_target(_Dummy(), flag=value, count='1')[0], True)
    for value in ('0', 'false', 'FALSE', 'no', 'off', ''):
      self.assertIs(_sanitize_target(_Dummy(), flag=value, count='1')[0], False)

  def test_bool_native_values(self):
    self.assertIs(_sanitize_target(_Dummy(), flag=True, count=1)[0], True)
    self.assertIs(_sanitize_target(_Dummy(), flag=0, count=1)[0], False)

  def test_int_conversion(self):
    self.assertEqual(_sanitize_target(_Dummy(), flag='true', count='42')[1], 42)

  def test_invalid_bool_rejected(self):
    with self.assertRaises(error.InvalidArgumentError):
      _sanitize_target(_Dummy(), flag='maybe', count='1')

  def test_unknown_fields_are_dropped(self):
    self.assertEqual(_sanitize_target(_Dummy(), flag='false', count='7', extra='x'),
                     (False, 7))


class TokenIdTest(unittest.TestCase):
  def test_well_formed_id(self):
    self.assertEqual(len(token._decode_id('ab' * 32)), 32)

  def test_malformed_ids(self):
    for value in ('', 'zz' * 32, 'a' * 63, 'a' * 65, None, 123, 'a' * 64 + 'b'):
      self.assertIsNone(token._decode_id(value), value)

  def test_malformed_cookie_is_no_session(self):
    loop = asyncio.new_event_loop()
    try:
      self.assertIsNone(loop.run_until_complete(token.get('not-a-token', 2)))
      self.assertIsNone(loop.run_until_complete(
          token.update('not-a-token', 2, 60)))
      self.assertIs(loop.run_until_complete(
          token.delete('not-a-token', 2)), False)
    finally:
      loop.close()


class RemoteIPTest(unittest.TestCase):
  class _Headers(dict):
    pass

  class _Transport(object):
    def __init__(self, peername):
      self.peername = peername

    def get_extra_info(self, name):
      return self.peername if name == 'peername' else None

  class _Request(object):
    def __init__(self, headers=None, peername=None):
      self.headers = RemoteIPTest._Headers(headers or {})
      self.transport = (RemoteIPTest._Transport(peername)
                        if peername is not None else None)

  def setUp(self):
    self.old_header = options.ip_header

  def tearDown(self):
    options.ip_header = self.old_header

  def test_header_takes_first_address(self):
    options.ip_header = 'X-Forwarded-For'
    request = self._Request({'X-Forwarded-For': '203.0.113.7, 10.0.0.1'},
                            peername=('127.0.0.1', 1234))
    self.assertEqual(tools.get_remote_ip(request), '203.0.113.7')

  def test_missing_header_falls_back_to_peername(self):
    options.ip_header = 'X-Forwarded-For'
    request = self._Request(peername=('127.0.0.1', 1234))
    self.assertEqual(tools.get_remote_ip(request), '127.0.0.1')

  def test_no_transport_is_none(self):
    options.ip_header = ''
    self.assertIsNone(tools.get_remote_ip(self._Request()))


class FooterTest(unittest.TestCase):
  def setUp(self):
    self.old_htmls = options.footer_htmls
    self.old_site_url = options.site_url

  def tearDown(self):
    options.footer_htmls = self.old_htmls
    options.site_url = self.old_site_url

  def test_default_footer_uses_ascii_quotes(self):
    options.footer_htmls = ''
    options.site_url = 'https://example.test'
    htmls = builtin.get_footer_extra_htmls()
    self.assertTrue(any('target="_blank"' in html for html in htmls))
    self.assertFalse(any('”' in html or '“' in html for html in htmls))


class OAuthProvisionTest(unittest.TestCase):
  """The uname-collision path must never adopt a differently-linked account."""

  def setUp(self):
    self.loop = asyncio.new_event_loop()
    self.handler = types.SimpleNamespace(remote_ip='127.0.0.1')

  def tearDown(self):
    self.loop.close()

  def _provision(self, user_data=None):
    return self.loop.run_until_complete(
        oauthclient.OAuthCallbackHandler._provision_user(
            self.handler, 'oauth-new', user_data or {'uname': 'taken',
                                                     'mail': 'taken@example.test'}))

  def test_reuses_concurrent_insert(self):
    add = mock.AsyncMock(side_effect=error.UserAlreadyExistError('taken'))
    with mock.patch.object(user_module, 'add_by_oauth', add), \
        mock.patch.object(user_module, 'get_by_oauth_uid',
                          mock.AsyncMock(return_value={'_id': 9})):
      self.assertEqual(self._provision(), 9)

  def test_refuses_account_linked_to_other_identity(self):
    add = mock.AsyncMock(side_effect=error.UserAlreadyExistError('taken'))
    with mock.patch.object(user_module, 'add_by_oauth', add), \
        mock.patch.object(user_module, 'get_by_oauth_uid',
                          mock.AsyncMock(return_value=None)), \
        mock.patch.object(user_module, 'get_by_uname',
                          mock.AsyncMock(return_value={'_id': 7,
                                                       'uname': 'taken',
                                                       'oauth_uid': 'oauth-old'})):
      with self.assertRaises(error.UserAlreadyExistError):
        self._provision()

  def test_adopts_unlinked_account(self):
    add = mock.AsyncMock(side_effect=error.UserAlreadyExistError('taken'))
    set_by_uid = mock.AsyncMock(return_value={'_id': 8})
    with mock.patch.object(user_module, 'add_by_oauth', add), \
        mock.patch.object(user_module, 'get_by_oauth_uid',
                          mock.AsyncMock(return_value=None)), \
        mock.patch.object(user_module, 'get_by_uname',
                          mock.AsyncMock(return_value={'_id': 8,
                                                       'uname': 'taken'})), \
        mock.patch.object(user_module, 'set_by_uid', set_by_uid):
      self.assertEqual(self._provision(), 8)
      set_by_uid.assert_awaited_once_with(8, oauth_uid='oauth-new')


class StandaloneRenderTest(unittest.TestCase):
  def test_render_without_framework_home(self):
    """A site with no framework handlers must still be able to render."""
    with tempfile.TemporaryDirectory() as tmp:
      with open(os.path.join(tmp, 'solo.html'), 'w', encoding='utf-8') as f:
        f.write('{% extends "layout/simple.html" %}'
                '{% block body %}solo {{ handler.build_path()|length }}'
                '{% endblock %}')
      loop = asyncio.new_event_loop()
      asyncio.set_event_loop(loop)
      application = app.create_app(
          use_db=False, use_mq=False, static=False,
          include_framework_handlers=False,
          template_dirs=[tmp], site_name='Solo')

      class SoloHandler(base.Handler):
        async def get(self):
          self.render('solo.html')

      application.router.add_route('*', '/', SoloHandler, name='solo')
      server = TestServer(application, loop=loop)
      client = TestClient(server, loop=loop)
      loop.run_until_complete(client.start_server())
      try:
        response = loop.run_until_complete(client.get('/'))
        body = loop.run_until_complete(response.text())
        self.assertEqual(response.status, 200)
        self.assertIn('solo 1', body)
      finally:
        loop.run_until_complete(client.close())
        loop.run_until_complete(server.close())
        loop.close()
        asyncio.set_event_loop(None)


class ModelsArgumentTest(unittest.TestCase):
  def test_dotted_path_is_resolved(self):
    resolved = app._resolve_models(['vj4.model.oplog'])
    self.assertEqual(resolved[0].__name__, 'vj4.model.oplog')

  def test_module_object_is_preserved(self):
    module = types.ModuleType('example_model')
    self.assertIs(app._resolve_models([module])[0], module)


class PackagingTest(unittest.TestCase):
  def test_setup_metadata(self):
    setup_py = os.path.abspath(
        os.path.join(os.path.dirname(__file__), '..', '..', 'setup.py'))
    with mock.patch('setuptools.setup') as setup:
      runpy.run_path(setup_py, run_name='__main__')
    kwargs = setup.call_args[1]
    self.assertEqual(kwargs['name'], 'vjf')
    self.assertEqual(kwargs['version'], '4.0.3')
    self.assertEqual(kwargs['python_requires'], '>=3.8')
    self.assertNotIn('aiomongo', ' '.join(kwargs['install_requires']))
    self.assertIn('ui/templates/layout/basic.html',
                  kwargs['package_data']['vj4'])
    self.assertIn('_vendor/aiomongo/LICENSE',
                  kwargs['package_data']['vj4'])
    scripts = [item for item in kwargs['entry_points']['console_scripts']]
    self.assertIn('vjf-server=vj4.server:main', scripts)

  def test_vendored_aiomongo(self):
    from vj4._vendor import aiomongo
    self.assertTrue(aiomongo.__file__.endswith('aiomongo/__init__.py'))
    self.assertTrue(hasattr(aiomongo, 'Collection'))
    from vj4 import db
    self.assertIs(db.aiomongo, aiomongo)


class NoDatabaseAppTest(unittest.TestCase):
  """A stateless site must not 500 on pages that need no persistence."""

  @classmethod
  def setUpClass(cls):
    cls.loop = asyncio.new_event_loop()
    asyncio.set_event_loop(cls.loop)
    cls.application = app.create_app(use_db=False, use_mq=False, static=False,
                                     site_name='TestSite')
    cls.server = TestServer(cls.application, loop=cls.loop)
    cls.client = TestClient(cls.server, loop=cls.loop)
    cls.loop.run_until_complete(cls.client.start_server())

  @classmethod
  def tearDownClass(cls):
    cls.loop.run_until_complete(cls.client.close())
    cls.loop.run_until_complete(cls.server.close())
    cls.loop.close()
    asyncio.set_event_loop(None)

  def _get(self, path, allow_redirects=False):
    return self.loop.run_until_complete(
        self.client.get(path, allow_redirects=allow_redirects))

  def test_home(self):
    self.assertEqual(self._get('/').status, 200)

  def test_about(self):
    self.assertEqual(self._get('/about').status, 200)

  def test_language_switch_is_stateless(self):
    response = self._get('/lang/en_US')
    self.assertEqual(response.status, 302)
    self.assertEqual(response.headers.get('Location'), '/')

  def test_builtin_user_page(self):
    self.assertEqual(self._get('/user/1').status, 200)

  def test_unknown_user_without_db_is_404(self):
    self.assertEqual(self._get('/user/999').status, 404)

  def test_unconfigured_oauth_is_user_facing(self):
    response = self._get('/login')
    self.assertEqual(response.status, 500)
    self.assertIn('OAuth is not configured',
                  self.loop.run_until_complete(response.text()))


if __name__ == '__main__':
  unittest.main()
