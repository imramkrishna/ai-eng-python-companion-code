"""A small XML renderer so clients can negotiate Accept: application/xml."""

from xml.etree.ElementTree import Element, SubElement, tostring

from rest_framework.renderers import BaseRenderer


def _build(parent: Element, value) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            _build(SubElement(parent, key), item)
    elif isinstance(value, list):
        for item in value:
            _build(SubElement(parent, "item"), item)
    elif value is not None:  # None becomes an empty element
        parent.text = str(value).lower() if isinstance(value, bool) else str(value)


class XMLRenderer(BaseRenderer):
    media_type = "application/xml"
    format = "xml"
    charset = "utf-8"

    def render(self, data, accepted_media_type=None, renderer_context=None) -> bytes:
        root = Element("response")
        _build(root, data)
        return tostring(root, encoding="utf-8", xml_declaration=True)
