import logging

from odoo import api, models

_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = 'res.partner'

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)
        for partner in partners:
            if partner.supplier_rank > 0:
                partner._notify_new_vendor()
        return partners

    def write(self, vals):
        # Catch the moment a contact becomes a vendor (rank goes from 0 to >0),
        # covering cases where it's quick-created first and only later
        # confirmed as a vendor (e.g. on PO/bill confirmation).
        became_vendor = self.env['res.partner']
        if vals.get('supplier_rank', 0) > 0:
            became_vendor = self.filtered(lambda p: not p.supplier_rank)

        res = super().write(vals)

        for partner in became_vendor:
            partner._notify_new_vendor()
        return res

    def _notify_new_vendor(self):
        self.ensure_one()
        template = self.env.ref(
            'Masa_vendor_creation_modification.mail_template_new_vendor',
            raise_if_not_found=False,
        )
        if not template:
            return

        group = self.env.ref(
            'Masa_vendor_creation_modification.group_vendor_creation_grc_notification',
            raise_if_not_found=False,
        )
        if not group:
            return

        recipient_emails = [email for email in group.users.mapped('email') if email]
        if not recipient_emails:
            _logger.warning(
                "No recipients with an email found in group "
                "'GRC/Data Team - Vendor Creation Notification'. "
                "Skipping notification for partner %s",
                self.id,
            )
            return

        try:
            template.send_mail(
                self.id,
                force_send=True,
                email_values={'email_to': ','.join(recipient_emails)},
            )
        except Exception:
            _logger.exception(
                "Failed to send new vendor notification email for partner %s",
                self.id,
            )
