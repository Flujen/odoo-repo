from odoo.tests.common import TransactionCase


class TestLibraryBook(TransactionCase):
    def test_create(self) -> None:
        record = self.env["library.book"].create({"name": "Test"})
        self.assertTrue(record.active)

    def test_inherited_field(self) -> None:
        record = self.env["library.book"].create({"name": "Test", "note": "Note"})
        self.assertEqual(record.note, "Note")

    def test_inherited_view(self) -> None:
        view = self.env.ref("library_book.library_book_view_form")
        arch = self.env["library.book"].get_view(view.id, "form")["arch"]
        self.assertIn('name="note"', arch)
