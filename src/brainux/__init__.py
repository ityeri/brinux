import asyncio
import logging
import os
from dataclasses import dataclass
from typing import Awaitable, Callable

import reger
from aiodocker import Docker
from aiodocker.containers import DockerContainer
from discord_self import Client
from discord_self import Message
from dotenv import load_dotenv

from .exec_shell import ExecShell
from .shell_pool import ShellPool, default_text_converter

_logger = logging.getLogger(__name__)


@dataclass
class BrainuxConfig:
    discord_token: str
    channel_id: int
    docker_base_url: str
    container_name: str
    reply_prefix: str
    text_converter: Callable[[str], Awaitable[str]] = default_text_converter


async def control_character_converter(s: str) -> str:
    return s.encode('latin-1', 'backslashreplace').decode('unicode_escape')


class BrainuxApp:
    def __init__(self, config: BrainuxConfig):
        self.config: BrainuxConfig = config
        self.client = Client()
        self.docker_client: Docker | None = None
        self.container: DockerContainer | None = None
        self.shell_pool: ShellPool | None = None

    async def init(self):
        self.docker_client = Docker(self.config.docker_base_url)
        self.container = await self.docker_client.containers.get(self.config.container_name)
        self.client.event(self.on_ready)

    async def run(self):
        await self.client.start(self.config.discord_token)

    async def on_ready(self):
        self.shell_pool = ShellPool(
            client=self.client,
            channel_id=self.config.channel_id,
            container=self.container,
            reply_prefix=self.config.reply_prefix,
            text_converter=self.config.text_converter
        )
        self.client.event(self.on_message)

    async def on_message(self, message: Message):
        await self.shell_pool.on_message(message)


def main():
    asyncio.run(amain())


async def amain():
    load_dotenv()
    reger.setup_logging()

    config = BrainuxConfig(
        discord_token=os.getenv('DISCORD_TOKEN'),
        channel_id=int(os.getenv('CHANNEL_ID')),
        docker_base_url=os.getenv('DOCKER_BASE_URL'),
        container_name=os.getenv('CONTAINER_NAME'),
        reply_prefix=os.getenv('REPLY_PREFIX'),
        text_converter=control_character_converter
    )

    app = BrainuxApp(config)
    await app.init()
    await app.run()


__all__ = [
    'main',
    'amain',
    'BrainuxApp',
    'BrainuxConfig',
    'ShellPool',
    'ExecShell'
]
