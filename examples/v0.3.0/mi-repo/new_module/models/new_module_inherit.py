from odoo import fields, models


# Example of extending a model: with "_inherit" and no "_name", the field is added to
# "new.module" itself. To extend a model of Odoo, name it here (for example
# "sale.order") and add its module to "depends".
class NewModuleInherit(models.Model):
    _inherit = "new.module"

    note = fields.Char()
