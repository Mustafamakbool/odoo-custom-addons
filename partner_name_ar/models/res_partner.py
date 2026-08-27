from odoo import api, fields, models
from odoo.osv import expression


class ResPartner(models.Model):
    _inherit = 'res.partner'

    name_ar = fields.Char("Name in Arabic")

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        domain = domain or []
        if name:
            name_domain = ['|', ('name_ar', operator, name), ('name', operator, name)]
            domain = expression.AND([domain, name_domain])

        return self._search(domain, limit=limit, order=order)


