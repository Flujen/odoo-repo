from odoo.tests.common import TransactionCase


class TestLibraryBook(TransactionCase):
    def test_create(self) -> None:
        record = self.env["library.book"].create({"name": "Test"})
        self.assertTrue(record.active)
