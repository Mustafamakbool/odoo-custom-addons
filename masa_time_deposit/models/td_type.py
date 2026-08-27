from odoo import api, fields, models


class TdType(models.Model):
    _name = 'td.type'
    _description = 'Time Deposit Type / Bank Configuration'

    name = fields.Char(string='Name', required=True)
    journal_id = fields.Many2one(
        comodel_name='account.journal',
        string='Journal',
        required=True,
        help='Bank journal used to post all Time Deposit entries for this configuration.',
    )
    bank_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Bank Account',
        required=True,
        help='Account debited/credited when the investment amount is deposited or returned.',
    )
    interest_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Interest Account',
        required=True,
        help='Account debited/credited for the investment principal on deposit and maturity entries.',
    )
    profit_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Profit Account',
        required=True,
        help='Counterpart account credited on each monthly interest journal entry.',
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        comodel_name='res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
    )

    _sql_constraints = [
        ('name_company_uniq', 'unique(name, company_id)',
         'A Time Deposit Type with this name already exists for this company.'),
    ]
