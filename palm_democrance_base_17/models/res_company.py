from odoo import api, fields, models


class Company(models.Model):
    _inherit = 'res.company'

    company_code = fields.Char(string="Company Code", help='Company code for integration with core system')
