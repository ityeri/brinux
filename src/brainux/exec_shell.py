import asyncio
from asyncio import Task

from aiodocker.containers import DockerContainer
from aiodocker.execs import Exec
from aiodocker.stream import Stream
from discord_self import Message
from discord_self import Thread


class ExecShell:
    def __init__(
            self,
            original_message: Message,
            reply_prefix: str,
            container: DockerContainer,
            max_message_body_length: int,
    ):
        self.original_message: Message = original_message
        self.reply_prefix: str = reply_prefix
        self.container: DockerContainer = container
        self.max_message_length: int = max_message_body_length
        self.thread: Thread | None = None
        self.exec: Exec | None = None
        self.followup_messages: list[Message] = list()
        self.running_task: Task | None = None

        self.acc_out_bytes: bytes = bytes()
        self.queued_input: bytes = bytes()

    async def init(self):
        self.thread = await self.original_message.create_thread(name=self.original_message.content)
        self.exec = await self.container.exec(self.original_message.content, stdin=True, tty=True)

    def start(self):
        self.running_task = asyncio.create_task(self.run())

    async def run(self):
        async with self.exec.start(detach=False) as stream:
            await asyncio.gather(self._run_reader(stream), self._run_writer(stream))

    async def _run_reader(self, stream: Stream):
        while True:
            msg = await stream.read_out()
            if msg is None:
                break

            self.acc_out_bytes += msg.data
            self.queued_input = bytes()

            text = self.acc_out_bytes.decode('utf-8')
            if len(self.followup_messages) * self.max_message_length < len(text):
                self.followup_messages.append(
                    await self.thread.send(content=f'{self.reply_prefix}')
                )

            await self.followup_messages[-1].edit(
                content= \
                    f'{self.reply_prefix}'
                    f'```ansi\n{text[len(text) // self.max_message_length * self.max_message_length:]}```'
            )

    async def _run_writer(self, stream: Stream):
        while True:
            if 0 < len(self.queued_input):
                await stream.write_in(self.queued_input)
                self.queued_input = bytes()

            await asyncio.sleep(0.01)

    def write(self, in_bytes: bytes):
        self.queued_input += in_bytes
