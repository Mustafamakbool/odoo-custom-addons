from odoo import api, fields, models


"""
Inherited so that base_partner fields available in accounts_democrance and no need to depened on crm module
"""

class Partner(models.Model):
    _name = "res.partner"
    _inherit = ["res.partner", "base.partner"]
