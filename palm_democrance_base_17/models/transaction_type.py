# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class TransactionTypes(models.Model):
    _name = 'transaction.types'
    _description = "Transaction Types"
    
    name = fields.Char(string="Name", required=True)
    code = fields.Char(string="Code", required=True)
    move_type = fields.Selection(
        selection=[
            ('entry', 'Journal Entry'),
            ('out_invoice', 'Customer Invoice'),
            ('out_refund', 'Customer Credit Note'),
            ('in_invoice', 'Vendor Bill'),
            ('in_refund', 'Vendor Credit Note'),
            ('out_receipt', 'Sales Receipt'),
            ('in_receipt', 'Purchase Receipt'),
        ],
        string='Move Type',
        required=True,
        default="entry",
    )
    company_id = fields.Many2one('res.company', required=True, readonly=True, default=lambda self: self.env.company)
    allowed_payment_journal_ids = fields.Many2many(
        'account.journal',
        string='Allowed Payment Journal',
        check_company=True,
        domain="[('type', '=', 'bank')]",
    )
    create_claim_entry = fields.Boolean("Create Claims Entry")
    create_commission_entry = fields.Boolean("Create Commission Entry")
    push_to_core = fields.Boolean("Push To Core", help="Pushes back payment information to sore system.")
    api_name = fields.Char(string="API Name")
    is_reversal = fields.Boolean("Is Reversal", default=False, help='Cancellation reversal, need to reconcile with orignal document.')


    _sql_constraints = [
        ('unique_code', 'unique(company_id, code)', 'The code must be unique per company.'),
    ]

    @api.constrains('create_claim_entry', 'create_commission_entry')
    def _check_percent(self):
        for rec in self:
            if rec.create_claim_entry and rec.create_commission_entry:
                raise ValidationError(_('Create Claims Entry and Create Commission entry both can not be selected.'))