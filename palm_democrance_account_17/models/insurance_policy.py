# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class InsurancePolicy(models.Model):
    _name = 'insurance.policy'
    _description = "Insurance Policy"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string="Name", index=True, copy=False, readonly=True)
    active = fields.Boolean(string="Active", copy=False, default=True)
    invoice_count = fields.Integer(string='Invoice Count', compute='_get_invoices')
    account_invoice = fields.One2many('account.move', 'insurance_policy_id', 'Account Invoice')

    _sql_constraints = [
        ('unique_name', 'unique(name)', 'Insurance Policy must be unique.'),
    ]

    @api.depends('account_invoice.insurance_policy_id')
    def _get_invoices(self):
        invoice_count = 0
        if self.account_invoice:
            invoice_count = len(self.account_invoice.ids)
        self.invoice_count = invoice_count

    def action_view_invoices(self):
        self.ensure_one()
        account_invoice = self.account_invoice
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "views": [[False, "tree"], [False, "form"]],
            "domain": [['id', 'in', account_invoice.ids]],
            "name": "Account Move",
        }