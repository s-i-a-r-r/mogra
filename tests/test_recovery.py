"""A lost managed Tor process may restart. A requested stop must win the race."""
import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from mogra.automatic import ManagedTor


class Recovery(unittest.IsolatedAsyncioTestCase):
    async def test_bounded_recovery(self):
        stopping = asyncio.Event()
        dead = Mock(returncode=1, wait=AsyncMock(return_value=1))
        spawn = AsyncMock(return_value=dead)
        tor = ManagedTor(dead, spawn, stopping, delays=(0, 0))
        self.assertEqual(await asyncio.wait_for(tor.wait(), 1), 1)
        self.assertEqual(spawn.await_count, 2)

    async def test_stop_during_backoff(self):
        stopping = asyncio.Event()
        dead = Mock(returncode=1, wait=AsyncMock(return_value=1))
        spawn = AsyncMock()
        tor = ManagedTor(dead, spawn, stopping, delays=(60,))
        task = asyncio.create_task(tor.wait())
        await asyncio.sleep(.01)
        stopping.set()
        await asyncio.wait_for(task, 1)
        spawn.assert_not_awaited()

    async def test_stop_during_spawn(self):
        stopping, entered, finish = asyncio.Event(), asyncio.Event(), asyncio.Event()
        dead = Mock(returncode=1, wait=AsyncMock(return_value=1))
        recovered = Mock(returncode=0, wait=AsyncMock(return_value=0))
        async def spawn():
            entered.set()
            await finish.wait()
            return recovered
        tor = ManagedTor(dead, spawn, stopping, delays=(0,))
        task = asyncio.create_task(tor.wait())
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        stopping.set()
        finish.set()
        await asyncio.gather(task, return_exceptions=True)
        await tor.close()
        self.assertIs(tor.child, recovered)
