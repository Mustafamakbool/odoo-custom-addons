from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime,date
from dateutil.relativedelta import relativedelta


@api.model
def _lang_get(self):
    return self.env['res.lang'].get_installed()


class ApprovalRequest(models.Model):
    _inherit = 'approval.request'

    partner_name = fields.Char(string="Partner Name")
    partner_name_ar = fields.Char("Name in Arabic")
    has_vendor_creation = fields.Selection(related="category_id.has_vendor_creation")

    street = fields.Char(string="Street")
    street2 = fields.Char()
    zip = fields.Char(string="Zip Code")
    city = fields.Char(string="City")
    country_id = fields.Many2one('res.country', string="Country")
    state_id = fields.Many2one('res.country.state', string="State", domain="[('country_id', '=', country_id)]")
    saudi_registration = fields.Boolean("Saudi Registration", default=True)
    cr_number = fields.Char(string='CR Number')
    vat = fields.Char(string='Tax ID')
    email = fields.Char()
    phone = fields.Char()
    mobile = fields.Char()
    website = fields.Char('Website')
    lang = fields.Selection(_lang_get, string='Language')
    tag_category_id = fields.Many2many('res.partner.category', string='Tags')
    IBAN = fields.Char('IBAN')
    expired_date = fields.Date(string="CR Expire Date")
    license_expired_date = fields.Date(string="License Expire Date")

    _sql_constraints = [
        ('cr_number_uniq', 'unique (cr_number)', "CR number must be unique"),
    ]

    @api.constrains('vat', 'saudi_registration', 'partner_name')
    def _check_vat_length(self):
        for record in self:
            if record.has_vendor_creation:
                if record.saudi_registration:
                    if record.vat:
                        if len(record.vat) != 15:
                            raise ValidationError("VAT Number must be exactly 15 digits long!")
                        if record.vat[0] != '3' or record.vat[-1] != '3':
                            raise ValidationError("First and last digits must be '3'! Note: the expected format is 310175397400003")
                        if not record.cr_number:
                            raise ValidationError("CR Number is required")

    @api.constrains('your_field')
    def _check_field_format(self):
        for record in self:
            if record.your_field:
                if len(record.your_field) != 15:
                    raise ValidationError("Field must be exactly 15 digits long!")
                if record.your_field[0] != '3' or record.your_field[-1] != '3':
                    raise ValidationError("First and last digits must be '3'!")

    def action_create_vendor(self):
        self.ensure_one()
        if not self.partner_name:
            raise UserError("Partner name is mandatory!")

        self.partner_id = self.env['res.partner'].with_context(approved_vendor=True).create({
            'name': self.partner_name,
            'name_ar': self.partner_name_ar,
            'is_company': True,
            'supplier_rank': 1,
            'street': self.street,
            'street2': self.street2,
            'zip': self.zip,
            'city': self.city,
            'state_id': self.state_id.id,
            'country_id': self.country_id.id,
            'saudi_registration': self.saudi_registration,
            'cr_number': self.cr_number,
            'vat': self.vat,
            'email': self.email,
            'phone': self.phone,
            'mobile': self.mobile,
            'website': self.website,
            'lang': self.lang,
            'IBAN': self.IBAN,
            'x_license_expired_date': self.license_expired_date,
            'x_expired_date': self.expired_date,
            'category_id': self.tag_category_id,
        })

        partner_ids = self.env.ref("approvals_vendor_creation.group_performance_department").users.mapped('partner_id')
        if partner_ids and self.partner_id:
            self.partner_id._notify(
                partner_ids=partner_ids.ids,
                body=self.env['ir.qweb']._render(
                        'approvals_vendor_creation.message_notify_vendor',
                        {   'partner_name': self.partner_name,
                            'country': self.country_id.display_name,
                            'user':self.env.user.display_name,
                            'time':datetime.now(),
                        },
                        minimal_qcontext=True
                    )
            )

        domain = [('res_model', '=', 'approval.request'), ('res_id', 'in', self.ids)]
        for attachment in self.env['ir.attachment'].search(domain):
            attachment.copy()
            attachment.write({
                'res_model': 'res.partner',
                'res_id': self.partner_id.id,
            })

    def action_confirm(self):
        self.ensure_one()

        if self.approval_type == "vendor"  and self.attachment_number < 1:
            raise UserError('Please ensure that certificates are attached.')

        res = super(ApprovalRequest, self).action_confirm()
        return res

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

    def action_send_expiration_reminder(self):
        """Called by cron job - sends email to approval admin group users
           for records expiring in exactly 2 months from today."""

        today = date.today()
        target_date = today + relativedelta(months=2)
        print(">>>>>>>>>>>>>>>>>>Today",target_date)

        # Find records expiring in 2 months
        expiring_records = self.search([
            ('expired_date', '<=', target_date),
            ('has_vendor_creation', '!=', 'no'),
        ])

        partner_records = self.search([
            ('expired_date', '=', today),
            ('has_vendor_creation', '=', 'required'),
            ('partner_id', '!=', False),
            ('partner_id.is_block', '=', False),
        ])
        if partner_records:
            for line in partner_records:
                if line.partner_id:
                    line.partner_id.write({'is_block':True})

        if not expiring_records:
            return



        # Get the email template
        template = self.env.ref(
            'approvals_vendor_creation.email_template_expiration_reminder_approval'
        )
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')

        for record in expiring_records:
            admin_users = record.category_id.approver_ids

            if admin_users:
                record_url = f"{base_url}/web#id={record.id}&model={self._name}&view_type=form"
                mail = self.env['mail.mail'].create({
                    'subject': f'️ Expiration License Reminder:  {record.name} - expires on{record.expired_date} ',
                    'email_from': self.env.user.login,
                    'recipient_ids': [(4, rec.user_id.partner_id.id) for rec in admin_users],  # partner_ids
                    'body_html': f"""
                                           <div>
                                               <p>Dear Team,</p>
                                               <p>⚠️ Expiration Reminder: <strong>{record.name}</strong></p>
                                             The following approval request is expiring in <strong>2 months</strong>.
                        Please review it and take the necessary action.

                                    <!-- URL Button -->
                                    <a href="{record_url}"
                                       style="
                                           display: inline-block;
                                           padding: 10px 20px;
                                           background-color: #875A7B;
                                           color: #ffffff;
                                           text-decoration: none;
                                           border-radius: 5px;
                                           font-weight: bold;
                                           margin-top: 15px;
                                       ">
                                        View Vendor Request
                                    </a>

                                    <br/><br/>
                                            </div>
                                       """,
                    'auto_delete': True,
                })
                mail.send()
    def action_send_license_expired_date_reminder(self):
        """Called by cron job - sends email to approval admin group users
           for records expiring in exactly 2 months from today."""

        today = date.today()
        target_date = today + relativedelta(months=2)

        # Find records expiring in 2 months
        expiring_records = self.search([
            ('license_expired_date', '<=', target_date),
            ('has_vendor_creation', '!=', 'no'),
        ])
        partner_records = self.search([
            ('license_expired_date', '=', today),
            ('has_vendor_creation', '=', 'required'),
            ('partner_id', '!=', False),
            ('partner_id.is_block','=', False),
        ])
        if partner_records:
                for line in partner_records:
                    if line.partner_id:
                        line.partner_id.write({'is_block': True})

        if not expiring_records:
            return


        # Get the email template
        template = self.env.ref(
            'approvals_vendor_creation.email_template_expiration_reminder_license_approval'
        )
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')


        for record in expiring_records:
            admin_users = record.category_id.approver_ids

            if admin_users:
                record_url = f"{base_url}/web#id={record.id}&model={self._name}&view_type=form"
                mail = self.env['mail.mail'].create({
                    'subject': f'️ Expiration License Reminder:  {record.name} - expires on{record.license_expired_date} ',
                    'email_from': self.env.user.login,
                    'recipient_ids': [(4, rec.user_id.partner_id.id) for rec in admin_users],  # partner_ids
                    'body_html': f"""
                                                  <div>
                                                      <p>Dear Team,</p>
                                                      <p>⚠️ Expiration License Reminder: <strong>{record.name}</strong></p>
                                                    The following approval request is expiring in <strong>2 months</strong>.
                               Please review it and take the necessary action.

                                           <!-- URL Button -->
                                           <a href="{record_url}"
                                              style="
                                                  display: inline-block;
                                                  padding: 10px 20px;
                                                  background-color: #875A7B;
                                                  color: #ffffff;
                                                  text-decoration: none;
                                                  border-radius: 5px;
                                                  font-weight: bold;
                                                  margin-top: 15px;
                                              ">
                                               View Vendor Request
                                           </a>

                                           <br/><br/>
                                                   </div>
                                              """,
                    'auto_delete': True,
                })
                mail.send()
