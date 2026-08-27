# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    commission_percentage = fields.Float(string='Commission Percentage', related='company_id.commission_percentage', readonly=False,)
    commission_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string="Commission Journal",
        related='company_id.commission_journal_id', readonly=False,
        check_company=True,
        domain="[('type', '=', 'general')]",
        help='The accounting journal where commission entries will be registered')
    commission_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Commission Account",
        related='company_id.commission_account_id', readonly=False,
        check_company=True)
    commission_payable_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Commission Payable Receivable Account",
        related='company_id.commission_payable_receivable_account_id', readonly=False,
        check_company=True)
    intercompany_partner_id = fields.Many2one(
        comodel_name='res.partner',
        string="InterCompany Partner",
        related='company_id.intercompany_partner_id', readonly=False,
        check_company=True)
    receivable_payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string="Receviable Payment Terms",
        related='company_id.receivable_payment_term_id', readonly=False,
        check_company=True)
    payable_payment_term_id = fields.Many2one(
        comodel_name='account.payment.term',
        string="Payable Payment Terms",
        related='company_id.payable_payment_term_id', readonly=False,
        check_company=True)
    claim_percentage = fields.Float(string='Claims Percentage', related='company_id.claim_percentage',
                                         readonly=False, )
    claim_journal_id = fields.Many2one(
        comodel_name='account.journal',
        string="Claims Journal",
        related='company_id.claim_journal_id', readonly=False,
        check_company=True,
        domain="[('type', '=', 'general')]",
        help='The accounting journal where Claims entries will be registered')
    claim_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Claims Account",
        related='company_id.claim_account_id', readonly=False,
        check_company=True)
    claim_payable_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        string="Claims Payable Receivable Account",
        related='company_id.claim_payable_receivable_account_id', readonly=False,
        check_company=True)

    # def set_values(self):
    #     super(ResConfigSettings, self).set_values()
    #     params = self.env['ir.config_parameter']
    #     params.set_param('palm_democrance_account_17.commission_percentage', self.commission_percentage)
    #     params.set_param('palm_democrance_account_17.commission_journal_id', self.commission_journal_id.id)
    #     params.set_param('palm_democrance_account_17.commission_account_id', self.commission_account_id.id)
    #     params.set_param('palm_democrance_account_17.commission_payable_receivable_account_id', self.commission_payable_receivable_account_id.id)
    #     params.set_param('palm_democrance_account_17.intercompany_partner_id', self.intercompany_partner_id.id)
    #
    #
    # @api.model
    # def get_values(self):
    #     res = super(ResConfigSettings, self).get_values()
    #     params = self.env['ir.config_parameter']
    #     commission_journal_id = params.get_param('palm_democrance_account_17.commission_journal_id', default=False)
    #     commission_account_id = params.get_param('palm_democrance_account_17.commission_account_id', default=False)
    #     commission_payable_receivable_account_id = params.get_param('palm_democrance_account_17.commission_payable_receivable_account_id', default=False)
    #     intercompany_partner_id = params.get_param('palm_democrance_account_17.intercompany_partner_id', default=False)
    #
    #     res.update(
    #         commission_percentage=params.get_param('palm_democrance_account_17.commission_percentage', 0.0),
    #     )
    #     if commission_journal_id:
    #         res.update(commission_journal_id = int(commission_journal_id))
    #     if commission_account_id:
    #         res.update(commission_account_id = int(commission_account_id))
    #     if commission_payable_receivable_account_id:
    #         res.update(commission_payable_receivable_account_id = int(commission_payable_receivable_account_id))
    #     if intercompany_partner_id:
    #         res.update(intercompany_partner_id = int(intercompany_partner_id))
    #     return res