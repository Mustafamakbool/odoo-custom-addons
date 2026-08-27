# coding: utf-8
from odoo import fields, models


class ProductUom(models.Model):
    _inherit = 'uom.uom'

    def _compute_quantity(self, qty, to_unit, round=True, rounding_method='UP', raise_if_failure=True):
        res = super(ProductUom, self)._compute_quantity(qty, to_unit, False, rounding_method, raise_if_failure)
        return res