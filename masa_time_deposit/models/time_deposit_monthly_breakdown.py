from odoo import fields, models


class TimeDepositMonthlyBreakdown(models.Model):
    _name = 'time.deposit.monthly.breakdown'
    _description = 'Time Deposit Monthly Interest Breakdown'
    _order = 'date_from'

    time_deposit_id = fields.Many2one(
        comodel_name='time.deposit',
        string='Time Deposit',
        required=True,
        ondelete='cascade',
    )
    month_label = fields.Char(string='Month', readonly=True)
    date_from = fields.Date(string='From', readonly=True)
    date_to = fields.Date(string='To', readonly=True)
    days = fields.Integer(string='Days', readonly=True)
    interest_amount = fields.Monetary(string='Interest', readonly=True)
    currency_id = fields.Many2one(related='time_deposit_id.currency_id', string='Currency')
    move_id = fields.Many2one(
        comodel_name='account.move',
        string='Interest Journal Entry',
        readonly=True,
    )
