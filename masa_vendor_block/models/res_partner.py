from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError

access_error_message = "Not Allowed to Perform this action: contact Administrator"

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_block = fields.Boolean("Block",copy=False,readonly=True)
    x_expired_date = fields.Date(string="CR Expire Date")
    x_license_expired_date = fields.Date(string="License Expire Date")



    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        domain = domain or []
        domain.append((('is_block', '=', False)))
        return super()._name_search(name, domain, operator, limit, order)
    
    
    
    # @api.model
    # def name_search(self, name='', args=None, operator='ilike', limit=100):
    #     domain = args or []
    #     domain += [('is_block', '=', False)]
    
    #     return self.search(domain, limit=limit).name_get()


    def ublock(self):
        self.is_block = False
