from lxml import etree
from zeep import Client
from zeep.exceptions import Fault
from zeep.helpers import serialize_object

client = Client("soap/stations.wsdl")
message = client.create_message(client.service, "GetLatestReading", stationCode="KTM")
print(etree.tostring(message, pretty_print=True).decode())

reading = client.service.GetLatestReading(stationCode="KTM")
print(type(reading).__name__, serialize_object(reading, dict))

try:
    client.service.GetLatestReading(stationCode="XYZ")
except Fault as exc:
    print(f"Fault: {exc.message} (code={exc.code})")
