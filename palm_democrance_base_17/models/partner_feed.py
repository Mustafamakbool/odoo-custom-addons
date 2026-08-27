from odoo import api, fields, models
from odoo.exceptions import UserError, AccessDenied
from odoo.exceptions import ValidationError

from odoo.addons.palm_democrance_base_17.models.base_partner import SELECTION_PARTNER_ID_TYPES

class PartnerFeed(models.Model):
    _name = 'partner.feed'
    _inherit = ['base.partner', 'base.channel.feed', 'mail.thread', 'mail.activity.mixin']
    _description = 'Partner Feed'
    mapping_object = 'channel.partner.mapping'

    name = fields.Char("Name")
    email = fields.Char("Email")
    nation_code = fields.Char("Nation Code")
    phone = fields.Char("Phone")
    mobile = fields.Char("Mobile")
    partner_id_type = fields.Selection(SELECTION_PARTNER_ID_TYPES)
    partner_id_number = fields.Char("ID Number")
    address_type = fields.Selection([('ar', 'Arabic'), ('en', 'English')], string="Address Type")
    additional_number = fields.Char("Additional Number")
    building_number = fields.Char("Building Number")
    street = fields.Char("Street")
    district = fields.Char("District")
    zip = fields.Char("Zip")
    country_code = fields.Char("Country Code")
    vat = fields.Char("TAX ID")
    technical_note = fields.Text(readonly=True,default="-")
    partner_state = fields.Char("Partner State")
    company_registry = fields.Char("Company Registry")


    _sql_constraints = [
        ('channel_doc_id', 'unique (channel_doc_id)', 'The channel_doc_id number must be unique!'),
    ]


    # @api.constrains('channel_doc_id')
    # def _check_channel_doc_id(self):
    #     for record in self:
    #         if record.channel_doc_id:
    #             if self.env['partner.feed'].sudo().search_count([('channel_doc_id','=',record.channel_doc_id)]) > 1:
    #                 raise UserError("channel_doc_id  already exists")



    # @api.constrains('iqama_number')
    # def _check_iqama_number(self):
    #     for record in self:
    #         if record.iqama_number:
    #             if self.env['partner.feed'].sudo().search_count([('iqama_number','=',record.iqama_number)]) > 1:
    #                 raise UserError("iqama_number  already exists")

    # @api.model
    # def create(self, vals):
    #     if 'channel_doc_id' in vals:
    #         existing_customer = self.env['partner.feed'].search([('channel_doc_id', '=', vals['channel_doc_id'])], limit=1)
    #         if existing_customer:
    #             raise ValidationError('A customer with this channel_doc_id already exists.')
    #     if 'name' not in vals:
    #         vals['name'] = vals['channel_doc_id']
    #     if 'name' in vals:
    #         if vals['name'] == False:
    #             vals['name'] = vals['channel_doc_id']
    #     return super(PartnerFeed, self).create(vals)



    def fetch_record_vals(self):
        vals = super().fetch_record_vals()
        vals.update({
            'ref': self.partner_id_number,
            'name': self.name,
            'company_type': 'company' if self.customer_type_2 == 'corp' else 'person',
            'street': self.street,
            'street2': self.district,
            'city': self.city,
            'zip': self.zip,
            'phone': self.phone,
            'mobile': self.mobile,
            'email': self.email,
            'vat': self.partner_id_number if self.partner_id_type in ['TIN','OTH'] else '',
            'partner_id_type': self.partner_id_type,
            'customer_rank': 1,
            'l10n_sa_edi_plot_identification': self.additional_number, #in l10n_sa_edi
            'l10n_sa_edi_building_number': self.building_number, #in l10n_sa_edi
            'company_registry':self.company_registry,
        })
        country = False
        if self.country_code:
            country = self.env['res.country'].sudo().search([('code', '=', self.country_code)], limit=1)
            if country:
                vals['country_id'] = country.id
        if self.partner_state:
            partner_state = self.env['res.country.state'].sudo().search([('name', '=', self.partner_state.strip())], limit=1)
            if partner_state:
                vals['state_id'] = partner_state.id
            else:
                if not country:
                    country = self.env['res.country'].sudo().search([('code', '=', 'SA')], limit=1)
                first_chars = ''.join(word[0] for word in self.partner_state.strip().split(" "))
                new_state = self.env['res.country.state'].sudo().search([('code','=', str(first_chars).upper())], limit=1)
                if not new_state:
                    new_state = self.env['res.country.state'].sudo().create({
                        'name':self.partner_state,
                        'code': str(first_chars).upper(),
                        'country_id': country.id
                    })
                vals['state_id'] = new_state.id
        if self.beneficiary_bank and self.beneficiary_iban:
            bank = self.env['res.bank'].sudo().search([('bic', '=', self.beneficiary_bank_code)], limit=1)
            if not bank:
                bank = self.env['res.bank'].sudo().search([('name', '=', self.beneficiary_bank)], limit=1)
            vals['bank_ids'] = [(0,0, {
                'acc_number': self.beneficiary_iban,
                'bank_id': bank.id if bank else False,
                'acc_holder_name': self.name,
                'allow_out_payment': True,
            })]
        return vals

    def action_open_partner(self):
        mapping = self.env['channel.partner.mapping'].search([('feed_id', '=', self.id)], limit=1)
        if mapping and mapping.odoo_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Partner',
                'view_mode': 'form',
                'res_model': 'res.partner',
                'res_id': mapping.odoo_id.id,
            }

    def action_open_partner_mapping(self):
        mapping = self.env['channel.partner.mapping'].search([('feed_id', '=', self.id)], limit=1)
        if mapping:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Partner Mapping',
                'view_mode': 'form',
                'res_model': 'channel.partner.mapping',
                'res_id': mapping.id,
            }

