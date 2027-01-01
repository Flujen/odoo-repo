from odoo import fields, models


class NewModule(models.Model):
    _name = "new.module"
    _description = "New module"

    name = fields.Char(required=True)
    active = fields.Boolean(default=True)
