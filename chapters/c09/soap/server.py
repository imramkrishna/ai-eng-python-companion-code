"""Tiny SOAP 1.1 endpoint for the fictional Himal Stations service."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from lxml import etree

NS = {"s": "http://schemas.xmlsoap.org/soap/envelope/", "t": "urn:example:himal-stations"}
DATA = {"KTM": ("2025-12-05T09:00:00+05:45", "88.4", "141.0"),
        "PKR": ("2025-12-05T09:00:00+05:45", "31.2", "52.7")}
OK = """<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>
<GetLatestReadingResponse xmlns="urn:example:himal-stations"><stationCode>{0}</stationCode>
<observedAt>{1}</observedAt><pm25>{2}</pm25><pm10>{3}</pm10>
</GetLatestReadingResponse></s:Body></s:Envelope>"""
FAULT = """<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>
<s:Fault><faultcode>s:Client</faultcode><faultstring>Unknown station code '{0}'</faultstring>
</s:Fault></s:Body></s:Envelope>"""

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        doc = etree.fromstring(self.rfile.read(int(self.headers["Content-Length"])))
        code = doc.findtext(".//t:stationCode", namespaces=NS)
        if code in DATA:
            status, body = 200, OK.format(code, *DATA[code])
        else:
            status, body = 500, FAULT.format(code)
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/xml; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def log_message(self, *a): pass

HTTPServer(("127.0.0.1", 8019), H).serve_forever()
