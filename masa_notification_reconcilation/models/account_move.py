import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('amount_residual', 'move_type', 'state', 'company_id')
    def _compute_payment_state(self):
        bill_moves = self.filtered(lambda m: m.move_type in ('in_invoice', 'in_refund'))
        payment_state_before = {move.id: move.payment_state for move in bill_moves}

        super()._compute_payment_state()

        newly_paid = bill_moves.filtered(
            lambda m: payment_state_before.get(m.id) != 'paid' and m.payment_state == 'paid'
        )
        if newly_paid:
            _logger.info(
                "masa_notification_reconcilation: bills newly turned Paid: %s",
                newly_paid.ids,
            )
        for move in newly_paid:
            move._notify_bill_paid()

    def _notify_bill_paid(self):
        self.ensure_one()
        _logger.info(
            "masa_notification_reconcilation: _notify_bill_paid called for bill %s (%s)",
            self.id, self.name,
        )

        request = self.env['approval.request'].sudo().search(
            [('vendor_bill_id', '=', self.id)], limit=1
        )
        if not request:
            _logger.info(
                "masa_notification_reconcilation: bill %s has no linked approval.request, skipping.",
                self.id,
            )
            return

        template = self.env.ref(
            'masa_notification_reconcilation.mail_template_bill_paid',
            raise_if_not_found=False,
        )
        if not template:
            _logger.warning(
                "masa_notification_reconcilation: mail template not found, skipping bill %s.",
                self.id,
            )
            return

        recipient_users = request.approver_ids.mapped('user_id') | request.request_owner_id
        recipient_emails = [email for email in recipient_users.mapped('email') if email]
        if not recipient_emails:
            _logger.warning(
                "masa_notification_reconcilation: no recipients with an email found for "
                "approval request %s (bill %s). Skipping paid notification.",
                request.id, self.id,
            )
            return
        email_to = ','.join(recipient_emails)

        try:
            mail_id = template.send_mail(
                self.id,
                force_send=False,
                email_values={
                    'email_to': email_to,
                    'email_from': self.company_id.email or self.env.user.email,
                },
            )
            _logger.info(
                "masa_notification_reconcilation: sent mail.mail id=%s for bill %s to %s",
                mail_id, self.id, email_to,
            )
        except Exception:
            _logger.exception(
                "masa_notification_reconcilation: failed to send bill paid notification for bill %s to %s",
                self.id, email_to,
            )