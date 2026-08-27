from odoo import fields, models
from odoo.exceptions import UserError


class TimeDepositTerminationWizard(models.TransientModel):
    _name = 'time.deposit.termination.wizard'
    _description = 'Time Deposit Termination Wizard'

    time_deposit_id = fields.Many2one(
        comodel_name='time.deposit',
        string='Time Deposit',
        required=True,
    )
    termination_date = fields.Date(string='Termination Date', required=True)
    reason = fields.Char(string='Reason', required=True)
    comment = fields.Text(string='Comment')

    def action_confirm_with_interest(self):
        self._confirm('with_interest')

    def action_confirm_without_interest(self):
        self._confirm('without_interest')

    def _confirm(self, termination_type):
        self.ensure_one()
        td = self.time_deposit_id
        if self.termination_date < td.start_date or self.termination_date > td.end_date:
            raise UserError('Termination Date must fall within the Time Deposit period.')
        # The termination is not applied here: it is submitted for approval.
        # It runs later, from stored values, via Execute Termination — so the
        # pop-up is shown only once and the approver sees the requested type.
        td._submit_termination_request(
            termination_date=self.termination_date,
            reason=self.reason,
            comment=self.comment,
            termination_type=termination_type,
        )
