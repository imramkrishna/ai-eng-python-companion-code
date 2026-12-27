import sys

import httpx

sys.path.insert(0, "tests")
from fake_airnode import FakeAirNode  # noqa: E402

from pulse.airnode import ClientCredentialsAuth, iter_readings

fake = FakeAirNode()
auth = ClientCredentialsAuth(
    "https://auth.airnode.example/oauth/token", "pulse-etl", "s3cret"
)
client = httpx.Client(
    base_url="https://api.airnode.example",
    auth=auth,
    transport=httpx.MockTransport(fake),
)
with client:
    readings = list(iter_readings(client, "KTM-01"))
    print(f"{len(readings)} readings, last: {readings[-1]}")
    fake.revoked.add("tok-1")  # the vendor rotates keys behind our back
    first = next(iter_readings(client, "KTM-01", page_size=5))
print(*fake.log, sep="\n")
