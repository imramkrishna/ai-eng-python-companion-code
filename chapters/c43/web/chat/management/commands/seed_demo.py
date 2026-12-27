from django.core.management.base import BaseCommand

from accounts.models import User
from chat.models import Conversation, Message
from chat.streaming import CITATIONS


class Command(BaseCommand):
    help = "Create a demo user and conversations for screenshots."

    def handle(self, *args, **options) -> None:
        user, _ = User.objects.get_or_create(
            username="sita", defaults={"role": "analyst"}
        )
        user.set_password("atlas-demo-pass")
        user.save()
        Conversation.objects.filter(owner=user).delete()
        c = Conversation.objects.create(owner=user, title="PM2.5 alert procedure")
        Conversation.objects.create(owner=user, title="March sensor outage")
        Conversation.objects.create(owner=user, title="API rate limits")
        Message.objects.create(
            conversation=c,
            role="user",
            content="What should I do when Kathmandu PM2.5 goes above 55?",
        )
        Message.objects.create(
            conversation=c,
            role="assistant",
            content="PM2.5 above 55.4 µg/m³ is classed as Unhealthy. The runbook says "
            "to flag the reading, check the sensor heartbeat, and notify the on-call "
            "analyst before publishing the daily report.",
            citations=CITATIONS,
        )
        self.stdout.write(f"seeded conversation {c.pk}")
