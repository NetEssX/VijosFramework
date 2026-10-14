import asyncio

import aioamqp

from vj4.util import options

options.define('mq_host', default='localhost', help='Message queue hostname or IP address.')
options.define('mq_vhost', default='/', help='Message queue virtual host.')

# The live connection and the channels keyed by name. State is plain objects
# rather than pending futures: a failed connect used to leave a future with an
# exception nobody awaited, which the event loop then reported as
# "Future exception was never retrieved".
_protocol = None
_channels = {}


async def _connect():
  global _protocol
  if _protocol is not None:
    return _protocol
  _, protocol = await aioamqp.connect(host=options.mq_host,
                                      virtualhost=options.mq_vhost)
  _protocol = protocol
  asyncio.get_event_loop().create_task(_wait_protocol(protocol))
  return protocol


async def _wait_protocol(protocol):
  global _protocol
  await protocol.wait_closed()
  if _protocol is protocol:
    _protocol = None


async def channel(key=None):
  if not key:
    return await (await _connect()).channel()
  if key in _channels:
    return _channels[key]
  channel = await (await _connect()).channel()
  _channels[key] = channel
  asyncio.get_event_loop().create_task(_wait_channel(channel, key))
  return channel


async def _wait_channel(channel, key):
  await channel.close_event.wait()
  if _channels.get(key) is channel:
    del _channels[key]
