from channels.generic.websocket import AsyncWebsocketConsumer

from .live import owner_group


class DocumentStatusConsumer(AsyncWebsocketConsumer):
    async def connect(self) -> None:
        user = self.scope["user"]
        if not user.is_authenticated:
            await self.close(code=4401)
            return
        self.group = owner_group(user.pk)
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()

    async def disconnect(self, code: int) -> None:
        if hasattr(self, "group"):
            await self.channel_layer.group_discard(self.group, self.channel_name)

    async def document_status(self, event: dict) -> None:
        # type "document.status" is dispatched to this method by name.
        await self.send(text_data=event["html"])
