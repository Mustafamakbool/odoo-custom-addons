# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.addons.approvals.models.approval_category import CATEGORY_SELECTION


class ApprovalCategory(models.Model):
    _inherit = 'approval.category'

    approval_type = fields.Selection(selection_add=[('vendor', 'Create Vendors')])
    has_vendor_creation = fields.Selection(CATEGORY_SELECTION, string="Has Vendor Creation", default="no", required=True)
