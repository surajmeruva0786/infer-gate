import asyncio
from types import SimpleNamespace

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("onnxruntime")

from src.infergate import gateway
from src.infergate.llama import GatewayError
from src.infergate.operations import Quota


def test_sliding_quota_and_retry_after():
    now = [0.0]
    quota = Quota(2, lambda: now[0])
    quota.consume()
    now[0] = 1
    quota.consume()
    now[0] = 59.4
    with pytest.raises(GatewayError) as rejected:
        quota.consume()
    assert (rejected.value.status, rejected.value.retry_after) == (429, 1)
    now[0] = 60
    quota.consume()


def test_disconnect_cancels_operation_and_releases_slot():
    async def check():
        active = asyncio.Event()
        slots = asyncio.Semaphore(1)

        async def work():
            async with slots:
                active.set()
                await asyncio.Event().wait()

        async def receive():
            await active.wait()
            return {"type": "http.disconnect"}

        with pytest.raises(GatewayError) as cancelled:
            await gateway.while_connected(SimpleNamespace(receive=receive), work())
        assert cancelled.value.status == 499
        assert not slots.locked()

    asyncio.run(check())


def test_admission_caps_concurrency_and_cancelled_waiter(monkeypatch):
    async def check():
        admitted = asyncio.Queue()
        release = asyncio.Event()
        slots = asyncio.Semaphore(2)
        app = SimpleNamespace(state=SimpleNamespace(generation_slots=slots))

        async def backend(request, chat):
            admitted.put_nowait(request)
            await release.wait()

        monkeypatch.setattr(gateway, "complete", backend)
        requests = [
            SimpleNamespace(app=app, state=SimpleNamespace(metrics={}))
            for _ in range(3)
        ]
        chat = SimpleNamespace(model="manual")
        tasks = [
            asyncio.create_task(gateway.admitted(request, chat, 0))
            for request in requests
        ]
        await admitted.get()
        await admitted.get()
        await asyncio.sleep(0)
        assert admitted.empty() and slots.locked()
        tasks[2].cancel()
        with pytest.raises(asyncio.CancelledError):
            await tasks[2]
        release.set()
        await asyncio.gather(*tasks[:2])
        assert admitted.empty() and not slots.locked()

    asyncio.run(check())
