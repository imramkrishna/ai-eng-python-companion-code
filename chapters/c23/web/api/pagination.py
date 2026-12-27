from rest_framework.pagination import CursorPagination, PageNumberPagination


class AtlasPagePagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"  # clients may ask for fewer or more...
    max_page_size = 50  # ...but never more than this


class MessageCursorPagination(CursorPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
    ordering = ("created_at", "id")  # must be unique and unchanging
