from odoo.tests.common import TransactionCase


class TestNewModule(TransactionCase):
    def test_create(self) -> None:
        record = self.env["new.module"].create({"name": "Test"})
        self.assertTrue(record.active)

    def test_inherited_field(self) -> None:
        record = self.env["new.module"].create({"name": "Test", "note": "Note"})
        self.assertEqual(record.note, "Note")

    def test_inherited_view(self) -> None:
        view = self.env.ref("new_module.new_module_view_form")
        arch = self.env["new.module"].get_view(view.id, "form")["arch"]
        self.assertIn('name="note"', arch)
