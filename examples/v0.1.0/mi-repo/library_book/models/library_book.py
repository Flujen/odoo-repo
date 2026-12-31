from odoo import fields, models


class LibraryBook(models.Model):
    _name = "library.book"
    _description = "Library book"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
