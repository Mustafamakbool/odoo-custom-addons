from odoo import api, fields, models


class AccountTax(models.Model):
    _inherit = 'account.tax'

    channel_doc_id = fields.Char(string="Channel Document No", help="Database id of tax in core system. Unique identifier")