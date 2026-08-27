# -*- coding: utf-8 -*-

from odoo import fields, models, api, _


class ResCompany(models.Model):
    _inherit = "res.company"


    commission_percentage = fields.Float(string='Commission Percentage')
    commission_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string="Commission Journal",
        check_company=True,
        domain="[('type', '=', 'general')]",
        help='The accounting journal where commission entries will be registered')
    commission_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Commission Account",
        check_company=True)
    commission_payable_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Commission Payable Receivable Account",
        check_company=True)
    intercompany_partner_id = fields.Many2one(
        comodel_name='res.partner',
        string="InterCompany Partner",
        check_company=True)
    receivable_payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string='Receviable Payment Terms',
        check_company=True,
    )
    payable_payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string='Payable Payment Terms',
        check_company=True,
    )
    claim_percentage = fields.Float(string='Claims Percentage')
    claim_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string="Claims Journal",
        check_company=True,
        domain="[('type', '=', 'general')]",
        help='The accounting journal where Claims entries will be registered')
    claim_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Claims Account",
        check_company=True)
    claim_payable_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Claims Payable Receivable Account",
        check_company=True)