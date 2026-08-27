from odoo import api, fields, models, _
from odoo.tools import float_compare, float_round

import requests
import hashlib
import time
import json
import datetime
from datetime import date, datetime, timedelta
from odoo.exceptions import UserError, ValidationError
from odoo.addons.account.models.account_move import PAYMENT_STATE_SELECTION


import logging
_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    insurance_policy_id = fields.Many2one(
        'insurance.policy',
        string='Policy No',
        compute='_compute_insurance_policy_id', inverse='_inverse_insurance_policy_id', store=True, readonly=False,
        required=False,
        recursive=True,
    )
    transaction_no = fields.Char(string="Endorsement/Claim No",
                                 compute='_compute_transaction_no',
                                 inverse='_inverse_transaction_no',
                                 store=True, readonly=False, required=False,
                                 recursive=True, help='Transaction Number'
    )
    payment_mode = fields.Selection([('CC', 'CC'), ('Tamara', 'Tamara'), ('IBAN', 'IBAN')], string="Payment Mode", help='Mode of payment')
    pay_collection_account = fields.Char(string="Pay Collection Account",  help="used for making the payment with this journal")
    channel_doc_id = fields.Char(string="Core Reference Number", help="Document number of core system", readonly=True, index=True)
    transaction_type_id = fields.Many2one(
        'transaction.types',
        string='Transaction Type',
        check_company=True,
        help='Type of transaction', readonly=True
    )
    je_move_ids = fields.Many2many(
        'account.move', 'account_move_claim_rel', 'move_id', 'claims_move_id', 'Related Moves',
        copy=False)
    org_account_move_ids_je = fields.Many2many(
        'account.move', 'account_move_claim_rel', 'claims_move_id', 'move_id', 'Account Move Related',
        copy=False)

    api_response_type = fields.Selection([
        ('success', 'Success'),
        ('error', 'Error')
            ], string="API Response Type",help='Type of API Response', readonly=True)
    api_response_message = fields.Text("API Response Message", readonly=True)
    api_response_code = fields.Char(string="API Response Code", readonly=True)
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('creators', 'Creators'),
            ('posted', 'Posted'),
            ('cancel', 'Cancelled'),
        ],
        string='Status',
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
        default='draft',
        inverse='_inverse_payment_state',
    )
    payment_state = fields.Selection(
        selection=PAYMENT_STATE_SELECTION,
        string="Payment Status",
        compute='_compute_payment_state', store=True, readonly=True,
        copy=False,
        tracking=True,
        inverse='_inverse_payment_state',
    )
    commission_master_id = fields.Many2one(
        'commission.master',
        string='Aggregator Commission',
        check_company=True,
        help='Aggregator Commission', readonly=True
    )

    @api.depends('line_ids.matched_debit_ids.debit_move_id.move_id.insurance_policy_id', 'line_ids.matched_credit_ids.credit_move_id.move_id.insurance_policy_id')
    def _compute_insurance_policy_id(self):
        for record in self:
            # if record.line_ids.matched_debit_ids.debit_move_id.move_id.insurance_policy_id or record.line_ids.matched_credit_ids.credit_move_id.move_id.insurance_policy_id:
            #     record.insurance_policy_id = record.line_ids.matched_debit_ids.debit_move_id.move_id.insurance_policy_id.id or record.line_ids.matched_credit_ids.credit_move_id.move_id.insurance_policy_id.id

            reconciled_move_lines = record.line_ids.mapped('matched_debit_ids').mapped('debit_move_id') + record.line_ids.mapped('matched_credit_ids').mapped('credit_move_id')
            moves_with_insurance_policy_id = reconciled_move_lines.mapped('move_id').filtered(lambda x: x.insurance_policy_id)
            if moves_with_insurance_policy_id:
                record.insurance_policy_id = moves_with_insurance_policy_id[0].insurance_policy_id.id

    @api.onchange('insurance_policy_id')
    def _inverse_insurance_policy_id(self):
        for record in self:
            if record.insurance_policy_id:
                record.line_ids.matched_debit_ids.debit_move_id.move_id.insurance_policy_id = record.line_ids.matched_credit_ids.credit_move_id.move_id.insurance_policy_id = record.insurance_policy_id.id

    @api.depends('line_ids.matched_debit_ids.debit_move_id.move_id.transaction_no', 'line_ids.matched_credit_ids.credit_move_id.move_id.transaction_no')
    def _compute_transaction_no(self):
        for record in self:
            # moves = record.line_ids.matched_debit_ids.mapped('debit_move_id') + record.line_ids.matched_credit_ids.mapped('credit_move_id')
            # if moves and moves.mapped('move_id') and moves.mapped('move_id').filtered(lambda x: x.transaction_no):

            reconciled_move_lines = record.line_ids.mapped('matched_debit_ids').mapped('debit_move_id') + record.line_ids.mapped('matched_credit_ids').mapped('credit_move_id')
            moves_with_transaction_no = reconciled_move_lines.mapped('move_id').filtered(lambda x: x.transaction_no)
            if moves_with_transaction_no:
                record.transaction_no = moves_with_transaction_no[0].transaction_no

    @api.onchange('transaction_no')
    def _inverse_transaction_no(self):
        for record in self:
            if record.transaction_no:
                record.line_ids.matched_debit_ids.debit_move_id.move_id.transaction_no = record.line_ids.matched_credit_ids.credit_move_id.move_id.transaction_no = record.transaction_no


    @api.onchange('payment_state', 'state')
    def _inverse_payment_state(self):
        self.action_push_to_core()
        # self.env.ref('palm_democrance_account_17.ir_cron_push_data_to_core')._trigger()

    # transaction_type = fields.Selection([
    #     ('NB', 'New Business'),
    #     ('CN', 'Cancellation'),
    #     ('EE', 'Enhancing Endorsement'),
    #     ('ER', 'Reducing Endorsement'),
    #     ('RN', 'Renewal'),
    #     ('CR', 'Claims Recovery'),
    #     ('RA', 'Reverse Adjustment'),
    #     ('CP', 'Claims Payment'),
    #     ('RI', 'Recovery Initiation'),
    #     ('RC', 'Recovery Collected'),
    #     ('FN', 'Others Finance Transaction'),
    #     ('JE', 'journal Entry'),
    #         ], string="Transaction Type",help='Type of transaction', readonly=True)


    def action_post(self):
        res = super(AccountMove, self).action_post()
        for move in self.filtered(lambda x: x.state == 'posted' and x.transaction_type_id):
            if move.transaction_type_id.create_claim_entry and not move.je_move_ids:
                move.create_claims_entry()
            elif move.transaction_type_id.create_commission_entry and not move.je_move_ids:
                move.create_commission_entry()
            if move.transaction_type_id.is_reversal:
                move.reconcile_with_original_move()
                move.create_reverse_entries()

        return res

    def button_draft(self):
        if self.filtered(lambda x: x.channel_doc_id and x.api_response_code):
            raise ValidationError(_('You can not Reset to Draft, as it has been pushed to Core system.'))

        res = super(AccountMove, self).button_draft()
        for move in self.filtered(lambda x: x.state == 'draft' and x.je_move_ids and x.channel_doc_id):
            move.je_move_ids.filtered(lambda x: x.state != 'draft').sudo().button_draft()

            if move.company_id.intercompany_partner_id:
                other_company = self.env['res.company'].sudo().search([
                    ('partner_id', 'parent_of', move.company_id.intercompany_partner_id.id)], limit=1)
                other_company_moves = self.sudo().search([('channel_doc_id','=',move.channel_doc_id), ('company_id','=',other_company.id),
                                                          ('state','=','posted'), ('id','!=',move.id)])
                if other_company_moves:
                    other_company_moves.with_user(other_company.intercompany_user_id.id).button_draft()

        return res

    def button_cancel(self):
        if self.filtered(lambda x: x.channel_doc_id and x.api_response_code):
            raise ValidationError(_('You can not Cancel, as it has been pushed to Core system.'))
        res = super(AccountMove, self).button_cancel()
        for move in self.filtered(lambda x: x.state == 'cancel' and x.je_move_ids and x.channel_doc_id):
            move.je_move_ids.filtered(lambda x: x.state == 'posted').sudo().button_draft()
            move.je_move_ids.sudo().button_cancel()

            if move.company_id.intercompany_partner_id:
                other_company = self.env['res.company'].sudo().search([
                    ('partner_id', 'parent_of', move.company_id.intercompany_partner_id.id)], limit=1)
                other_company_moves = self.sudo().search([('channel_doc_id','=',move.channel_doc_id), ('company_id','=',other_company.id),
                                                          ('state','!=','cancel'), ('id','!=',move.id)])
                if other_company_moves:
                    other_company_moves.filtered(lambda x: x.state == 'posted').sudo().button_draft()
                    other_company_moves.with_user(other_company.intercompany_user_id.id).button_cancel()
            move.je_move_ids = [(6,0, [])]
        return res

    def reconcile_with_original_move(self):
        return True

    def create_reverse_entries(self):
        if not self.reversed_entry_id:
            return
        if self.reversed_entry_id.je_move_ids:
            related_moves = self.reversed_entry_id.sudo().je_move_ids.filtered(lambda x:x.company_id.id == self.company_id.id)
            if not related_moves:
                return
            reversed_move  = related_moves._reverse_moves(default_values_list=[{
                        'date': self.date,
                        'skip_validation': True,
                        'insurance_policy_id': self.insurance_policy_id.id if self.insurance_policy_id else False,
                        'transaction_no': self.transaction_no,
                        'channel_doc_id': self.channel_doc_id,
                        'company_id': self.company_id.id,
            }])
            reversed_move.action_post()

            other_company = self.env['res.company'].sudo().search(
                [('partner_id', 'parent_of', self.company_id.intercompany_partner_id.id)], limit=1)
            related_moves = self.reversed_entry_id.sudo().je_move_ids.filtered(lambda x:x.company_id.id == other_company.id)
            other_reversed_move  = related_moves.with_user(other_company.intercompany_user_id.id)._reverse_moves(default_values_list=[{
                        'date': self.date,
                        'skip_validation': True,
                        'insurance_policy_id': self.insurance_policy_id.id if self.insurance_policy_id else False,
                        'transaction_no': self.transaction_no,
                        'channel_doc_id': self.channel_doc_id,
                        'company_id': other_company.id,
            }])
            other_reversed_move.action_post()

            self.sudo().je_move_ids = [(6, 0, [reversed_move.id, other_reversed_move.id])]
        return True

    def _get_claims_commission_je_vals(self):
        vals = {
            'move_type': 'entry',
            'invoice_date': self.invoice_date,
            'date': self.invoice_date,
            'channel_doc_id': self.channel_doc_id,
            'company_id': self.company_id.id,
            'skip_validation': True,
            'insurance_policy_id': self.insurance_policy_id.id if self.insurance_policy_id else False,
            'transaction_no': self.transaction_no,
        }
        return vals


    def create_claims_entry(self):
        amount = self.amount_untaxed
        company = self.company_id

        claim_amount = 0.0
        if company.claim_percentage:
            precision = self.env['decimal.precision'].sudo().precision_get('Product Price')
            claim_amount = float_round(amount * (company.claim_percentage / 100.0), precision_digits=precision)

        if not claim_amount:
            return True

        transaction_no = self.transaction_no if self.transaction_no else self.channel_doc_id
        policy_no = self.insurance_policy_id.name if self.insurance_policy_id else ''

        line_vals = []
        claim_account =  company.claim_account_id
        claim_payable_receivable_account = company.claim_payable_receivable_account_id
        income_expense_line = self.line_ids.filtered(lambda l: l.account_id.internal_group in ('income', 'expense'))
        if income_expense_line and income_expense_line[0].balance < 0.0:
            credit_account = claim_account
            debit_account = claim_payable_receivable_account
        else:
            credit_account = claim_payable_receivable_account
            debit_account = claim_account

        name = 'Claims fees: ' + policy_no
        if transaction_no:
            name = name +'/'+str(transaction_no)

        for line_type in ['CR', 'DB']:
            v = {
                'name': name,
                'partner_id' : company.intercompany_partner_id.id,
            }
            if line_type == 'DB':
                v['account_id'] = debit_account.id
                v['debit'] = claim_amount
                v['credit'] = 0
                if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = income_expense_line[0].analytic_distribution
            if line_type == 'CR':
                v['account_id'] = credit_account.id
                # v['partner_id'] = company.intercompany_partner_id.id
                v['debit'] = 0
                v['credit'] = claim_amount
                if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = income_expense_line[0].analytic_distribution
            line_vals.append((0, 0, v))

        move_vals = self._get_claims_commission_je_vals()
        move_vals['ref'] = 'Claims for '+self.name
        move_vals['journal_id'] = company.claim_journal_id.id
        move_vals['line_ids'] = line_vals

        claim_je = self.env['account.move'].sudo().create(move_vals)
        claim_je.sudo().action_post()

        # creating second entry
        other_company = self.env['res.company'].sudo().search([('partner_id', 'parent_of', company.intercompany_partner_id.id)], limit=1)
        claim_payable_receivable_account = other_company.claim_payable_receivable_account_id
        claim_account = other_company.claim_account_id
        # income_expense_line = self.line_ids.filtered(lambda l: l.account_id.internal_group in ('income', 'expense'))

        if income_expense_line and income_expense_line[0].balance < 0.0:
            credit_account = claim_payable_receivable_account
            debit_account = claim_account
        else:
            credit_account = claim_account
            debit_account = claim_payable_receivable_account

        other_company_aa_distribution = {}
        if income_expense_line and income_expense_line[0].analytic_distribution:
            aa_ids = []
            for aa_id, distribution in income_expense_line[0].analytic_distribution.items():
                aa_ids.append(int(aa_id))
            AnalyticAccount = self.env['account.analytic.account']
            for aa in AnalyticAccount.sudo().browse(aa_ids).filtered(lambda x: x.code):
                code = aa.code
                if code == '01': code='06'# in Tree InterCompany code=06
                analytic_account = AnalyticAccount.sudo().search([('code','=',code), ('company_id','=',other_company.id)], limit=1)
                if analytic_account:
                    other_company_aa_distribution[analytic_account.id] = 100

        line_vals = []
        for line_type in ['CR', 'DB']:
            v = {
                'name': name,
                'partner_id' : other_company.intercompany_partner_id.id,
            }
            if line_type == 'DB':
                v['account_id'] = debit_account.id
                # v['partner_id'] = other_company.intercompany_partner_id.id
                v['debit'] = claim_amount
                v['credit'] = 0
                if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = other_company_aa_distribution
            if line_type == 'CR':
                v['account_id'] = credit_account.id
                v['debit'] = 0
                v['credit'] = claim_amount
                if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = other_company_aa_distribution
            line_vals.append((0, 0, v))

        move_vals['line_ids'] = line_vals
        move_vals['company_id'] = other_company.id
        move_vals['journal_id'] = other_company.claim_journal_id.id
        claim_je_reversal = self.env['account.move'].with_user(other_company.intercompany_user_id.id).create(move_vals)
        claim_je_reversal.sudo().action_post()
        self.sudo().je_move_ids = [(6, 0, [claim_je.id, claim_je_reversal.id])]


    def create_commission_entry(self):
        amount = self.amount_untaxed
        company = self.company_id

        commission_amount, aggregator_commission= 0.0, 0.0
        precision = self.env['decimal.precision'].sudo().precision_get('Product Price')
        if self.commission_master_id:
            commission_amount = float_round(amount * (self.commission_master_id.company_commission_percent / 100.0), precision_digits=precision)
            aggregator_commission = float_round(amount * (self.commission_master_id.aggregator_commission_percent / 100.0), precision_digits=precision)
        else:
            if company.commission_percentage:
                commission_amount = float_round(amount * (company.commission_percentage / 100.0), precision_digits=precision)


        if not commission_amount:
            return True

        transaction_no = self.transaction_no if self.transaction_no else self.channel_doc_id
        policy_no = self.insurance_policy_id.name if self.insurance_policy_id else ''

        line_vals = []
        commission_account =  company.commission_account_id
        commission_payable_receivable_account = company.commission_payable_receivable_account_id
        income_expense_line = self.line_ids.filtered(lambda l: l.account_id.internal_group in ('income', 'expense'))
        if income_expense_line and income_expense_line[0].balance < 0.0:
            credit_account = commission_payable_receivable_account
            debit_account = commission_account
        else:
            credit_account = commission_account
            debit_account = commission_payable_receivable_account


        name = 'Commission fees: '+ policy_no
        if transaction_no:
            name = name +'/'+str(transaction_no)


        for line_type in ['CR', 'DB']:
            v = {
                'name': name,
                'partner_id' : company.intercompany_partner_id.id,
            }
            if line_type == 'DB':
                v['account_id'] = debit_account.id
                v['debit'] = commission_amount
                v['credit'] = 0
                if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = income_expense_line[0].analytic_distribution
            if line_type == 'CR':
                v['account_id'] = credit_account.id
                # v['partner_id'] = company.intercompany_partner_id.id
                v['debit'] = 0
                v['credit'] = commission_amount
                if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = income_expense_line[0].analytic_distribution
            line_vals.append((0, 0, v))

        move_vals = self._get_claims_commission_je_vals()
        move_vals['ref'] = 'Commission fees for '+self.name
        move_vals['journal_id'] = company.commission_journal_id.id
        move_vals['line_ids'] = line_vals

        commission_je = self.env['account.move'].sudo().create(move_vals)
        commission_je.sudo().action_post()

        ## aggregator commission 06 start
        if self.commission_master_id and aggregator_commission:
            line_vals = []
            for line_type in ['CR', 'DB']:
                v = {
                    'name': name,
                    'partner_id': company.intercompany_partner_id.id,
                }
                if line_type == 'DB':
                    v['account_id'] = debit_account.id
                    v['debit'] = 0
                    v['credit'] = aggregator_commission
                    if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                        v['analytic_distribution'] = income_expense_line[0].analytic_distribution
                if line_type == 'CR':
                    v['account_id'] = credit_account.id
                    v['debit'] = aggregator_commission
                    v['credit'] = 0
                    if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                        v['analytic_distribution'] = income_expense_line[0].analytic_distribution
                line_vals.append((0, 0, v))

            move_vals = self._get_claims_commission_je_vals()
            move_vals['ref'] = 'Aggregator commission fees for ' + self.name
            move_vals['journal_id'] = company.commission_journal_id.id
            move_vals['line_ids'] = line_vals

            commission_je = self.env['account.move'].sudo().create(move_vals)
            commission_je.sudo().action_post()
        ## aggregator commission 06 end

        # creating second entry
        other_company = self.env['res.company'].sudo().search([('partner_id', 'parent_of', company.intercompany_partner_id.id)], limit=1)
        commission_payable_receivable_account = other_company.commission_payable_receivable_account_id
        commission_account = other_company.commission_account_id
        income_expense_line = self.line_ids.filtered(lambda l: l.account_id.internal_group in ('income', 'expense'))
        if income_expense_line and income_expense_line[0].balance < 0.0:
            credit_account = commission_account
            debit_account = commission_payable_receivable_account
        else:
            credit_account = commission_payable_receivable_account
            debit_account = commission_account

        other_company_aa_distribution = {}
        if income_expense_line and income_expense_line[0].analytic_distribution:
            aa_ids = []
            for aa_id, distribution in income_expense_line[0].analytic_distribution.items():
                aa_ids.append(int(aa_id))

            AnalyticAccount = self.env['account.analytic.account']
            for aa in AnalyticAccount.sudo().browse(aa_ids).filtered(lambda x: x.code):
                code = aa.code
                if code == '01': code='06'# in Tree InterCompany code=06
                analytic_account = AnalyticAccount.sudo().search([('code','=',code), ('company_id','=',other_company.id)], limit=1)
                if analytic_account:
                    other_company_aa_distribution[analytic_account.id] = 100

        line_vals = []
        for line_type in ['CR', 'DB']:
            v = {
                'name': name,
                'partner_id' : other_company.intercompany_partner_id.id,
            }
            if line_type == 'DB':
                v['account_id'] = debit_account.id
                # v['partner_id'] = other_company.intercompany_partner_id.id
                v['debit'] = commission_amount
                v['credit'] = 0
                if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = other_company_aa_distribution
            if line_type == 'CR':
                v['account_id'] = credit_account.id
                v['debit'] = 0
                v['credit'] = commission_amount
                if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                    v['analytic_distribution'] = other_company_aa_distribution
            line_vals.append((0, 0, v))

        move_vals['line_ids'] = line_vals
        move_vals['ref'] = 'Commission fees for ' + self.name
        move_vals['company_id'] = other_company.id
        move_vals['journal_id'] = other_company.commission_journal_id.id
        commission_je_reversal = self.env['account.move'].with_user(other_company.intercompany_user_id.id).create(move_vals)
        commission_je_reversal.sudo().action_post()
        self.sudo().je_move_ids = [(6, 0, [commission_je.id, commission_je_reversal.id])]

        ## aggregator commission 01 start
        if self.commission_master_id and aggregator_commission:
            line_vals = []
            for line_type in ['CR', 'DB']:
                v = {
                    'name': name,
                    'partner_id' : other_company.intercompany_partner_id.id,
                }
                if line_type == 'DB':
                    v['account_id'] = debit_account.id
                    v['debit'] = 0
                    v['credit'] = aggregator_commission
                    if income_expense_line and debit_account.internal_group in ('income', 'expense'):
                        v['analytic_distribution'] = other_company_aa_distribution
                if line_type == 'CR':
                    v['account_id'] = credit_account.id
                    v['debit'] = aggregator_commission
                    v['credit'] = 0
                    if income_expense_line and credit_account.internal_group in ('income', 'expense'):
                        v['analytic_distribution'] = other_company_aa_distribution
                line_vals.append((0, 0, v))

            move_vals['line_ids'] = line_vals
            move_vals['ref'] = 'Aggregator commission fees for ' + self.name
            move_vals['company_id'] = other_company.id
            move_vals['journal_id'] = other_company.commission_journal_id.id
            commission_je_reversal = self.env['account.move'].with_user(other_company.intercompany_user_id.id).create(move_vals)
            commission_je_reversal.sudo().action_post()
            # self.sudo().je_move_ids = [(6, 0, [commission_je.id, commission_je_reversal.id])]
        ## aggregator commission 01 End


    @api.depends('partner_id', 'date', 'state', 'move_type')
    @api.depends_context('input_full_display_name','channel_doc_id')
    def _compute_display_name(self):
        result = super(AccountMove,self)._compute_display_name()
        for rec in self:
            rec.display_name = False if not rec.name else (
                '{}{}'.format(
                    rec.name, rec.channel_doc_id and '[%s] ' % rec.channel_doc_id or ''
                ))
        return result

    #### Push back to core ####

    def action_push_to_core(self):

        BaseConnector = self.env['base.channel.connector']
        for rec in self:
            _logger.info("recxxx %s state %s ",rec.name, rec.state)
            if rec.state not in ['posted', 'cancel'] or (not rec.transaction_type_id and not rec.transaction_type_id.push_to_core):
                _logger.info("Push to core skip1")
                continue
            if rec.state == 'posted' and rec.payment_state != 'paid':
                _logger.info("Push to core skip2")
                continue
            connector = BaseConnector.search([('company_id','=',rec.company_id.id)], limit=1)
            if not connector:
                _logger.info("Push to core skip3")
                continue

            status = False
            if rec.state == 'cancel':
                status = 'CANCELLED'
            elif rec.payment_state == 'paid':
                status = 'CONFIRMED'
            if not status:
                _logger.info("Push to core skip4")
                continue
            # status = "CONFIRMED"  # or "CANCELLED"

            url = connector.url
            api_key = connector.api_key
            api_secret = connector.api_secret
            api_name = rec.transaction_type_id.api_name
            if not api_name:
                continue

            headers = {
                'x-insmate-itntcode': 'TREE'
            }

            # Define the variables
            # url = "https://jenkins-bf-uat.tree.com.sa/api/openapi"
            # api_key = "b784bb61c3d24e57a3fd8a263ce0e893"
            # api_secret = "WjHLzfBKsEJDYdcaEiRTvlAIzl92RoCIqaYRGEZw41fKhIpAhuh6Tjrq57Gs7f6zycqmiI6GX01ibDS4ukKENaUzGvbhtlNO"
            # api_name = "tree_refund_callback"
            # payment_no = 'PT3000768395'
            payment_no = rec.channel_doc_id
            amount = rec.amount_total

            # Create the nonce and timestamp (using the current time in milliseconds)
            timestamp = int(time.time() * 1000)
            nonce = timestamp

            # Create the JSON request body
            json_request_body = json.dumps({
                "paymentNo": payment_no,
                "amount": amount,
                "currency": rec.currency_id.name,  # 'SAR'
                # "transDate": "24/08/2024 14:13:00",
                "transDate": rec.invoice_date.strftime('%d/%m/%Y')+' 00:00:00',
                "status": status,
                "comments": ""
            }, separators=(',', ':'))  # Ensure no spaces between separators

            # Hash the JSON request body using SHA-256
            json_request_body_sha256 = hashlib.sha256(json_request_body.encode('utf-8')).hexdigest()

            # Create the signature using SHA-256
            signature_data = api_key + str(timestamp) + str(
                nonce) + api_name + json_request_body_sha256 + api_secret
            signature = hashlib.sha256(signature_data.encode('utf-8')).hexdigest()

            # Construct the body
            body = {
                "apiName": "tree_refund_callback",
                "apiKey": api_key,
                "nonce": nonce,
                "timestamp": timestamp,
                "jsonRequestBody": json_request_body,
                "signature": signature
            }

            # Convert the body to JSON string
            # body_json = json.dumps(body)

            # Output the final body
            # print(body_json)

            response = requests.post(url, headers=headers, json=body)

            # Printing the response
            response = response.json()
            print(response)
            response_code = response.get('respCode', '2004')

            response_message = 'no payment need to approve'
            status = False
            if response_code == '0000': #Success
                response_data = response.get('respData', {})
                status = response_data.get('success', True)
                response_message = response.get('respMessage', '')
            elif response_code == '2004': # Failed
                response_message = response.get('respMessage', 'no payment need to approve')

            rec.write({
                'api_response_code': response_code,
                'api_response_type': 'success' if status else 'error',
                'api_response_message': response_message,
            })


    def cron_push_to_core(self):
        _logger.exception("Cron push to core started")
        bills = self.search([
                # ('move_type', '=', 'in_invoice'),
                # ('channel_doc_id', '!=', False),
                ('transaction_type_id.push_to_core', '=', True),
                ('api_response_type', '!=', 'success'),
                    '|',
                ('payment_state', '=', 'paid'),
                ('state', '=', 'cancel'),
            ])
        bills.action_push_to_core()
        _logger.info("push to core for %s",bills.mapped('name'))
        _logger.exception("Cron push to core Finished")

        return True

    @api.depends('bank_partner_id')
    def _compute_partner_bank_id(self):
        for move in self:
            bank_ids = move.bank_partner_id.bank_ids.filtered(
                lambda bank: not bank.company_id or bank.company_id == move.company_id)
            if move.channel_doc_id:
                feed = self.env['account.move.feed'].sudo().search([('channel_doc_id', '=', move.channel_doc_id)])
                if feed and feed.partner_iban:
                    bank_ids = bank_ids.filtered(lambda x: x.acc_number == feed.partner_iban)

            move.partner_bank_id = bank_ids[0] if bank_ids else False


    def update_analytic_account_in_counterpart_line(self):
        for move in self:
            lines_with_ad = move.line_ids.filtered(lambda x: x.analytic_distribution)
            lines_without_ad = move.line_ids.filtered(lambda x: not x.analytic_distribution)
            if lines_with_ad and lines_without_ad:
                lines_without_ad.analytic_distribution = lines_with_ad[0].analytic_distribution
                lines_without_ad._inverse_analytic_distribution()



class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    insurance_policy_id = fields.Many2one(
        related='move_id.insurance_policy_id', store=True, readonly=True,
        index=True,
        copy=False
    )
    transaction_no = fields.Char(
        related='move_id.transaction_no', store=True, readonly=True,
        index=True,
        copy=False
    )
    transaction_datetime = fields.Datetime("Transaction Date", readonly=True)
    bill_type = fields.Selection([
        ('DIRECT_PREM', 'DIRECT_PREM'),
        ('CLAIM_PAYMENT', 'CLAIM_PAYMENT'),
        ('CASH_CONTRA', 'CASH_CONTRA'),
    ], string="Bill Type", readonly=True)
    transaction_type_id = fields.Many2one(
        'transaction.types',
        string='Transaction Type',
        check_company=True,
        help='Type of transaction', readonly=True
    )
    account_code = fields.Char(string="Account Code", compute='_compute_account_code', store=True)

    analytic_distribution = fields.Json(
        compute="_compute_analytic_distribution",   # Added compute function
        inverse="_inverse_analytic_distribution", readonly=False, store=True
    ) # add the inverse function used to trigger the creation/update of the analytic lines accordingly (field originally defined in the analytic mixin)


    @api.depends('matched_debit_ids', 'matched_credit_ids', 'matching_number')
    def _compute_analytic_distribution(self):
        _logger.info('_compute_analytic_distribution called ######:')
        # for line in self:
        #     if not line.analytic_distribution:
        #         payment = line.move_id and line.move_id.payment_id
        #         _logger.info('_compute_analytic_distribution #####: payment %s',payment)
        #         if payment and payment.reconciled_bill_ids:
        #             analytic_distribution = payment.reconciled_bill_ids.invoice_line_ids.analytic_distribution
        #             if analytic_distribution:
        #                 line.analytic_distribution = analytic_distribution
        #                 _logger.info('_compute_analytic_distribution Payment je updated')
        #                 line._inverse_analytic_distribution()
        #         if payment and payment.reconciled_invoice_ids:
        #             analytic_distribution = payment.reconciled_invoice_ids.invoice_line_ids.analytic_distribution
        #             if analytic_distribution:
        #                 line.analytic_distribution = analytic_distribution
        #                 _logger.info(' _compute_analytic_distribution Payment je updated1')
        #                 line._inverse_analytic_distribution()
        # to update in payment jv
        # self.mapped('move_id').update_analytic_account_in_counterpart_line()

        # to update in payment reconciliation lines
        lines = self._all_reconciled_lines().filtered(lambda l: l.matched_debit_ids or l.matched_credit_ids)
        _logger.info(' _compute_analytic_distribution All Rec-lines Moves %s: ',lines.mapped('move_id'))

        reconcile_lines = self.env['account.move.line']
        account_moves = self.env['account.move']
        for move in lines.mapped('move_id'):
            for line in move.line_ids:
                if line.matched_debit_ids:
                    reconcile_lines |= line.matched_debit_ids.mapped('credit_move_id')
                    reconcile_lines |= line.matched_debit_ids.mapped('debit_move_id')
                if line.matched_credit_ids:
                    reconcile_lines |= line.matched_credit_ids.mapped('credit_move_id')
                    reconcile_lines |= line.matched_credit_ids.mapped('debit_move_id')

                lines_with_ad = reconcile_lines.filtered(lambda x: x.analytic_distribution)
                lines_without_ad = reconcile_lines.filtered(lambda x: not x.analytic_distribution)
                if lines_with_ad and lines_without_ad:
                    lines_without_ad.analytic_distribution = lines_with_ad[0].analytic_distribution
                    lines_without_ad._inverse_analytic_distribution()
                    _logger.info(' _compute_analytic_distribution lines updated')

        account_moves |= reconcile_lines.mapped('move_id')
        account_moves |= lines.mapped('move_id')
        account_moves |= self.mapped('move_id')
        account_moves.update_analytic_account_in_counterpart_line()

        # reconcile_lines.mapped('move_id').update_analytic_account_in_counterpart_line()
        # lines.mapped('move_id').update_analytic_account_in_counterpart_line()
        # self.mapped('move_id').update_analytic_account_in_counterpart_line()

    # temp script to update seg code in old trnsactions
    def update_seg_code_old_transactions(self):
        _logger.info("update_seg_code_old_transactions called")
        lines = self.env['account.move.line'].search([('analytic_distribution','=',False), ('move_id.payment_id','!=',False),
                                                      ('parent_state','=','posted')], order='id desc', limit=500)
        # lines = self.env['account.move'].browse(428).line_ids
        for line in lines.filtered(lambda x: not x.analytic_distribution and x.parent_state=='posted'):
            if line.analytic_distribution:
                continue
            line.analytic_distribution = line._compute_analytic_distribution()

        lines.mapped('move_id').update_analytic_account_in_counterpart_line()
        _logger.info("update_seg_code_old_transactions End")
        return True



    @api.depends('analytic_distribution', 'company_id', 'account_id', 'account_id.segment_code')
    def _compute_account_code(self):
        for rec in self:
            if rec.account_id.segment_code:
                account_code = rec.account_id.segment_code
            else:
                account_code = ".".join(filter(None, [
                    rec.company_id.company_code or '',
                    rec.account_id.code or ''
                ]))
                if rec.account_id.account_type == 'asset_cash':
                    company_code = rec.company_id.company_code
                    cost_center_code = '0001'
                    gl_code = rec.account_id.code
                    lob_code = '099'
                    region_code = rec.account_id.code[-3:]
                    inter_company_code = rec.company_id.company_code
                    nationality = '00'
                    future_code1 = '000'
                    future_code2 = '0000'
                    account_code = ".".join(filter(None, [
                        company_code, cost_center_code, gl_code, lob_code, region_code,
                        inter_company_code, nationality, future_code1, future_code2
                    ]))
                else:
                    if rec.analytic_distribution:
                        analytic_account_ids = []
                        for analytic, distribution in rec.analytic_distribution.items():
                            analytic_account_ids += [int(aa_id) for aa_id in analytic.split(',')]
                        analytic_account_ids = list(set(analytic_account_ids))

                        analytic_accounts = self.env['account.analytic.account'].browse(analytic_account_ids)
                        analytic_accounts_dict = {analytic_account.code: analytic_account.plan_id.sequence for analytic_account in analytic_accounts if analytic_account.code}
                        analytic_accounts_dict_array = [key for key, value in sorted(analytic_accounts_dict.items(), key=lambda item: item[1])]
                        if analytic_accounts_dict_array:
                            first_analytic_code = analytic_accounts_dict_array[0]
                            remaining_analytic_codes = ".".join(analytic_accounts_dict_array[1:])
                            account_code = ".".join(filter(None, [
                                rec.company_id.company_code or '',
                                first_analytic_code,
                                rec.account_id.code or '',
                                remaining_analytic_codes or '',
                            ]))
            rec.account_code = account_code
            _logger.info('Account code Sequence: %s', account_code)

