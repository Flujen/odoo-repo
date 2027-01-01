from odoo import fields, models


# Example of extending a model: with "_inherit" and no "_name", the field is added to
# "library.book" itself. To extend a model of Odoo, name it here (for example
# "sale.order") and add its module to "depends".
class LibraryBookInherit(models.Model):
    _inherit = "library.book"

    note = fields.Char()
