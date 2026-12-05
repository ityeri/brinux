from typing import Callable, Awaitable

from aiodocker.containers import DockerContainer
from discord_self import Client, TextChannel, Message

from .exec_shell import ExecShell


async def default_text_converter(s: str) -> str: return s


class ShellPool:
    def __init__(
            self,
            client: Client,
            channel_id: int,
            container: DockerContainer,
            reply_prefix: str,
            max_message_body_length: int = 1900,
            text_converter: Callable[[str], Awaitable[str]] = default_text_converter
    ):
        self.client: Client = client
        self.channel: TextChannel = client.get_channel(channel_id)
        self.container: DockerContainer = container
        self.reply_prefix: str = reply_prefix
        self.max_message_body_length: int = max_message_body_length
        self.text_converter: Callable[[str], Awaitable[str]] = text_converter
        # Key value is a starter message's id but also thread id. Discord API is just like that
        self.running_shells: dict[int, ExecShell] = dict()

    async def on_message(self, message: Message):
        if message.content.startswith(self.reply_prefix):
            return

        elif message.channel == self.channel:  # Message sent in parent channel
            new_shell = ExecShell(
                original_message=message,
                reply_prefix=self.reply_prefix,
                container=self.container,
                max_message_body_length=self.max_message_body_length
            )
            self.running_shells[message.id] = new_shell
            await new_shell.init()
            new_shell.start()

        elif message.channel.id in self.running_shells:
            shell = self.running_shells[message.channel.id]
            shell.write((await self.text_converter(message.content)).encode('utf-8'))
