from odoo import fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    time_deposit_id = fields.Many2one(
        comodel_name='time.deposit',
        string='Time Deposit',
        readonly=True,
        copy=False,
    )

    def action_post(self):
        result = super().action_post()
        time_deposits = self.mapped('time_deposit_id')
        if time_deposits:
            time_deposits.action_check_completed()
        return result

    def action_view_time_deposit(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Time Deposit',
            'res_model': 'time.deposit',
            'view_mode': 'form',
            'res_id': self.time_deposit_id.id,
        }
