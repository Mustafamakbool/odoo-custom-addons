# -*- coding: utf-8 -*-
from odoo import _, api, models, fields
from odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = "account.move"

    reverse_payment_voucher_id = fields.Many2one('account.move', string='Reversed Payment Voucher', readonly=True)