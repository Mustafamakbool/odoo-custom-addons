from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError

access_error_message = "Not Allowed to Perform this action: contact Administrator"

class ResPartner(models.Model):
    _inherit = 'res.partner'

    _sql_constraints = [('cr_number_uniq', 'unique (cr_number)', "CR number must be unique")]

    saudi_registration = fields.Boolean("Saudi Registration", default=True)
    ref = fields.Char("Code", readonly=True, default='/')
    IBAN = fields.Char('IBAN')
    cr_number = fields.Char(string='CR Number')


    def check_vendor_creation(self):
     self.ensure_one()
     categ = self.env.ref('approvals_vendor_creation.approval_category_data_vendor_creation')
     if (
        not self._context.get('approved_vendor')
        and self.supplier_rank > 0
        and self.env.user.id not in categ.approver_ids.mapped('user_id').ids
        and not self.env.user.has_group('approvals_vendor_creation.group_user_skip_vendor_create_approval')
    ):
        raise UserError('You are not permitted to create a vendor. Approval is required.')

    @api.model_create_multi
    def create(self, vals_list):
        if self._check_access_rights():
            raise ValidationError(access_error_message)
        res = super(ResPartner, self).create(vals_list)
        for partner in res:
            if partner.is_company and partner.saudi_registration:
                if not partner.cr_number:
                    if partner.company_registry:
                        partner.cr_number = partner.company_registry
                    elif partner.iqama_number:
                        partner.cr_number = partner.iqama_number
                    else:
                        raise ValidationError(_('CR Number is required for Saudi Registration'))
            partner.check_vendor_creation()
            sequence = self.env['ir.sequence'].next_by_code('res.partner') or _('New')
            partner.ref = sequence
        return res

    def unlink(self):
        if self._check_access_rights():
            raise ValidationError(access_error_message)
        return super(ResPartner, self).unlink()

    def write(self, vals):
        if self._check_access_rights():
            raise ValidationError(access_error_message)
        res = super(ResPartner, self).write(vals)
        for rec in self:
            if rec.is_company and rec.saudi_registration:
                if not rec.cr_number:
                    if rec.company_registry:
                        rec.cr_number = rec.company_registry
                    elif rec.iqama_number:
                        rec.cr_number = rec.iqama_number
                    else:
                        raise ValidationError(_('CR Number is required for Saudi Registration'))
        return res

    def _notify(self, partner_ids, body=None):
        """"""
        self.message_notify(
                partner_ids=partner_ids,
                body=body,
                record_name="",
                model_description=self._description,
                email_layout_xmlid='mail.mail_notification_layout',
                subject="New Vendor Created",
                subtitles=[]
        )

    def _check_access_rights(self):
        group_users = self.env.ref("approvals_vendor_creation.group_performance_department").users
        return self.env.user.id in group_users.ids

    @api.constrains('IBAN')
    def _check_iban_length(self):
        for record in self:
            if record.IBAN:
                # Remove spaces and convert to uppercase for validation
                clean_iban = record.IBAN.replace(' ', '').upper()

                if len(clean_iban) < 24 or len(clean_iban) > 34:
                    raise ValidationError(_(
                        'IBAN must be between 24 and 34 characters. '
                        'Current length: %d characters'
                    ) % len(clean_iban))

