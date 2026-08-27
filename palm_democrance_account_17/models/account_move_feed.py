from odoo import api, fields, models
from odoo.addons.palm_democrance_base_17.models.base_partner import SELECTION_PARTNER_ID_TYPES
from odoo.addons.palm_democrance_base_17.models.base_partner import SELECTION_PAYEE_TYPE


class AccountMoveFeed(models.Model):
    _name = 'account.move.feed'
    _inherit = ['base.channel.feed', 'mail.thread', 'mail.activity.mixin']
    _description = 'Account Move Feed'
    _rec_name = "complete_name"
    mapping_object = 'channel.accountmove.mapping'

    document_type = fields.Selection([
        ('receivable', 'Receivable'),
        ('payable', 'Payable'),
        ('journal_entry', 'Journal Entry'),
    ], string="Document Type", readonly=True)
    name = fields.Char(string="Document Number", readonly=True)
    complete_name = fields.Char('Complete Name', compute='_compute_complete_name', store=True, readonly=True)
    amount = fields.Float("Amount", readonly=True)
    currency = fields.Char("Currency", readonly=True)
    submit_date = fields.Datetime("Submit Date", readonly=True)
    payment_reference = fields.Char("Payment Reference", help='Reference number of the payment in the payment Channel.', readonly=True)
    pay_collection_account = fields.Char(string="Pay Collection Account", readonly=True,
                                         help="used for making the payment with this journal")
    payment_mode = fields.Selection([('CC', 'CC'), ('Tamara', 'Tamara'), ('IBAN', 'IBAN')], readonly=True, string="Payment Mode", help='Mode of payment')
    transaction_type = fields.Char(string='Transaction Type', help='Type of transaction', readonly=True)
    approve_state = fields.Selection([
        ('APPROVED', 'Approved'),
        ('PAID', 'Paid'),
        ('PENDING', 'Pending'),
        ('canceled', 'Canceled'),
    ], string="Approve Status", default=False, readonly=True)
    comment = fields.Text("Comments", readonly=True)
    ### Partner Fields
    partner_channel_doc_id = fields.Char('Partner Channel Doc ID', readonly=True)
    # customer_type_1 = fields.Selection([('policyholder', 'Policyholder'), ('claimant', 'Claimant'), ('driver', 'Driver'),
    #                                     ('others', 'Others')], string="Customer Type 1", readonly=True)
    customer_type_1 = fields.Selection(SELECTION_PAYEE_TYPE, string="Customer Type 1", readonly=True)
    customer_type_2 = fields.Selection([('corp', 'Corp'), ('individual', 'Individual'),], string="Customer Type 2", readonly=True)
    partner_name = fields.Char("Partner Name", readonly=True)
    partner_name_ar = fields.Char("Partner Name", readonly=True)
    partner_email = fields.Char("Partner Email", readonly=True)
    partner_nation_code = fields.Char("Partner Nation Code", readonly=True)
    partner_phone = fields.Char("Partner Phone", readonly=True)
    partner_mobile = fields.Char("Partner Mobile", readonly=True)
    partner_id_type = fields.Selection(SELECTION_PARTNER_ID_TYPES, readonly=True)
    partner_id_number = fields.Char("Partner ID Number", readonly=True)
    partner_address_type = fields.Selection([('ar', 'Arabic'), ('en', 'English')], readonly=True, string="Partner Address Type")
    partner_additional_number = fields.Char("Partner Additional Number", readonly=True)
    partner_building_number = fields.Char("Partner Building Number", readonly=True)
    partner_street = fields.Char("Partner Street", readonly=True)
    partner_city = fields.Char("Partner City", readonly=True)
    partner_district = fields.Char("Partner District", readonly=True)
    partner_zip = fields.Char("Partner Zip", readonly=True)
    partner_country_code = fields.Char("Partner Country Code", readonly=True)
    partner_state = fields.Char("Partner State", readonly=True)
    partner_company_registry = fields.Char("Company Registry", readonly=True)
    partner_iban = fields.Char("Partner IBAN", readonly=True)
    partner_bank_name = fields.Char("Partner Bank Name", readonly=True)
    partner_bank_code = fields.Char("Partner Bank Code", readonly=True)
    g1_attrs_lines = fields.One2many("account.move.line.feed", "feed_id", "G1 Attrs Lines", readonly=True)

    # Tax fields
    tax_channel_doc_id = fields.Char(string="Tax Channel Doc ID", readonly=True)
    tax_name = fields.Char(string="Tax Name", readonly=True)
    type_tax_use = fields.Selection([
        ('sale', 'Sale'),
        ('purchase', 'Purchase'),
        ('none', 'None'),
    ], string="Tax Type", readonly=True)
    tax_rate = fields.Float("Tax Rate", readonly=True)
    tax_price_include = fields.Boolean("Included in Price", readonly=True, help="Check this if the price you use on the product and invoices includes this tax.")
    policy_no = fields.Char("Policy No", readonly=False,  copy=False, help='g1_attrs_seg10 from feed data')
    transaction_no = fields.Char("Transaction No", readonly=False,  copy=False, help='g1_attrs_seg11 from feed data')
    reversal_channel_doc_id = fields.Char("Reversal Core Reference No.", readonly=True,  copy=False, help='Reversal core reference number, against which this feed will get reversed.')
    comm_sales_channel = fields.Char("Sales Channel", readonly=False, copy=False, help='Aggregator commission field, ex: Aggregator')
    comm_source = fields.Char("Source", readonly=False, copy=False, help='Aggregator commission field, ex: M402')


    def update_label_and_policy_no(self, move, trans_details, insurance_policy):
        new_name = False
        if move.journal_id.name == 'Commission':
            new_name = 'Commission fees: ' + trans_details
        if move.journal_id.name == 'Claims':
            new_name = 'Claims fees: ' + trans_details
        if new_name:
            move.line_ids.name = new_name

        if self.transaction_no and not move.transaction_no:
            move.transaction_no = self.transaction_no
        if not move.insurance_policy_id:
            move.insurance_policy_id = insurance_policy.id


    def write(self, vals):
        res = super(AccountMoveFeed, self).write(vals)
        for record in self:
            # if record.policy_no and record.create_date >= '2024-09-21':
            if record.policy_no:
                continue
            if vals.get('policy_no', False) and vals.get('transaction_no', False):
                mapping = self.env['channel.accountmove.mapping'].sudo().search([('feed_id', '=', record.id)], limit=1)
                if mapping and mapping.odoo_id:
                    move = mapping.odoo_id
                    if not move.insurance_policy_id:
                    # if True:
                        other_company = self.env['res.company'].sudo().search(
                            [('partner_id', 'parent_of', move.company_id.intercompany_partner_id.id)], limit=1)
                        other_company_user_id = other_company.intercompany_user_id.id

                        insurance_policy = record.get_insurance_policy()
                        move.insurance_policy_id = insurance_policy.id
                        if not move.transaction_no:
                            move.transaction_no = record.transaction_no

                        trans_details = str(vals.get('policy_no', '')) +'/'+str(vals.get('transaction_no', ''))
                        line_name = move.transaction_type_id.name +' '+trans_details
                        move.invoice_line_ids.name = line_name

                        if move.je_move_ids:
                            for je_move in move.je_move_ids:
                                record.update_label_and_policy_no(je_move, trans_details, insurance_policy)

                        other_move = self.env['account.move'].with_user(other_company_user_id).search([
                                ('channel_doc_id','=', move.channel_doc_id),
                                ('company_id','=', other_company.id),

                            ], limit=1)
                        if other_move:
                            record.update_label_and_policy_no(other_move, trans_details, insurance_policy)

        return res

    def get_transaction_type_move_mapping_dict(self, company):
        transaction_type_move_mapping = {}
        for rec in self.env['transaction.types'].sudo().search([('company_id','=',company.id)]):
            if not rec.code or not rec.move_type:
                continue
            transaction_type_move_mapping[rec.code] = rec.move_type
        return transaction_type_move_mapping

    @api.depends('document_type', 'name')
    def _compute_complete_name(self):
        for feed in self:
            feed_document_type_label = feed.document_type and dict(feed._fields['document_type'].selection).get(feed.document_type) or False
            feed.complete_name = feed.name + ((feed.name and feed.document_type) and ('- ' + feed_document_type_label))

    def get_insurance_policy(self):
        InsurancePolicy = self.env['insurance.policy']
        insurance_policy = InsurancePolicy.sudo().search([('name', '=', self.policy_no)], limit=1)
        if not insurance_policy:
            insurance_policy = InsurancePolicy.sudo().create({
                    'name': self.policy_no,
                    # 'code': self.policy_no
                })
        return insurance_policy

    def get_bank_details_dict(self, ):
        res = {}
        bank = self.env['res.bank'].sudo().search([('bic', '=', self.partner_bank_code)], limit=1)
        if not bank:
            bank = self.env['res.bank'].sudo().search([('name', '=', self.partner_bank_name)], limit=1)
        if bank:
            res =  {
                    'acc_number': self.partner_iban,
                    'bank_id': bank.id if bank else False,
                    'acc_holder_name': self.partner_name,
                    'allow_out_payment': True,
                }
        return res

    def get_commission_master_id(self):
        commission_master_id = False
        sales_channel = self.env['sales.channel'].sudo().search([('name', '=', self.comm_sales_channel)], limit=1)
        if sales_channel:
            commission_source = self.env['commission.source'].sudo().search(
                [('source', '=', self.comm_source), ('sales_channel_id', '=', sales_channel.id)], limit=1)
            if commission_source:
                commission_master = self.env['commission.master'].sudo().search([('comm_source_id', '=', commission_source.id)], limit=1)
                if commission_master:
                    commission_master_id = commission_master.id

        return commission_master_id


    def fetch_record_vals(self):
        move_vals = super().fetch_record_vals()
        partner_id = False
        if self.partner_channel_doc_id:
            partner_mapping = self.env['channel.partner.mapping'].sudo().search([('channel_doc_id', '=', self.partner_channel_doc_id)], limit=1)
            if partner_mapping:
                partner_id = partner_mapping.odoo_id and partner_mapping.odoo_id.id or False
                if partner_id and (self.partner_bank_code or self.partner_bank_name) and self.partner_iban:
                    if not partner_mapping.odoo_id.bank_ids:
                        bank_dict = self.get_bank_details_dict()
                        partner_mapping.odoo_id.bank_ids = [(0, 0, bank_dict)]
                    else:
                        # if partner_mapping.feed_id and partner_mapping.feed_id.beneficiary_iban:
                        if self.partner_iban:
                            existing_bank_details = partner_mapping.odoo_id.bank_ids.filtered(lambda x: x.acc_number == self.partner_iban)
                            if not existing_bank_details:
                                bank_dict = self.get_bank_details_dict()
                                partner_mapping.odoo_id.bank_ids = [(0, 0, bank_dict)]

            else:
                partner_feed = self.env['partner.feed'].sudo().search([('channel_doc_id', '=', self.partner_channel_doc_id)],
                                                       limit=1)
                if not partner_feed:
                    partner_feed_vals = {
                        'name': self.partner_name,
                        'channel_doc_id': self.partner_channel_doc_id,
                        'iqama_number': self.partner_channel_doc_id,
                        'channel_id': self.channel_id.id,
                        'customer_type_1': self.customer_type_1,
                        'customer_type_2': self.customer_type_2,
                        'address_type': self.partner_address_type,
                        'country_code': self.partner_nation_code,
                        'street': self.partner_street,
                        'district': self.partner_district,
                        'city': self.partner_city,
                        'zip': self.partner_zip,
                        'phone': self.partner_phone,
                        'mobile': self.partner_mobile,
                        'email': self.partner_email,
                        'additional_number': self.partner_additional_number,
                        'building_number': self.partner_building_number,
                        'beneficiary_iban': self.partner_iban,
                        'beneficiary_bank': self.partner_bank_name,
                        'beneficiary_bank_code': self.partner_bank_code,
                        'vat': self.partner_id_number if self.partner_id_type == 'TIN' else '',
                        'partner_id_number': self.partner_id_number or '',
                        'partner_id_type': self.partner_id_type,
                        'partner_state': self.partner_state,
                        'company_registry': self.partner_company_registry,
                    }
                    partner_feed = self.env['partner.feed'].create(partner_feed_vals)
                partner = partner_feed.do_action_process()
                partner_id = partner.id

        insurance_policy = False
        if self.policy_no:
            insurance_policy = self.get_insurance_policy()

        seg1 = self.g1_attrs_lines[0].g1_attrs_seg1
        company = self.env['res.company'].sudo().search([('company_code', '=', seg1)], limit=1)

        transaction_type_move_mapping = self.sudo().get_transaction_type_move_mapping_dict(company)
        move_type = transaction_type_move_mapping.get(self.transaction_type, False)
        if not move_type:
            if self.document_type == 'receivable': move_type = 'out_invoice'
            elif self.document_type == 'payable': move_type = 'in_invoice'


        payment_terms_id = False
        currency = self.env['res.currency'].sudo().search([('name', '=', self.currency)], limit=1)
        if move_type in ('out_invoice', 'out_refund'):
            journal = self.env['account.journal'].sudo().search([('type', '=', 'sale'), ('company_id', '=', company.id)], limit=1)
            payment_terms_id = company.receivable_payment_term_id and company.receivable_payment_term_id.id or False
        elif move_type in ('in_invoice', 'in_refund'):
            journal = self.env['account.journal'].sudo().search([('type', '=', 'purchase'), ('company_id', '=', company.id)], limit=1)
            payment_terms_id = company.payable_payment_term_id and company.payable_payment_term_id.id or False
        else:
            journal = self.env['account.journal'].sudo().search([('type', '=', 'general'), ('company_id', '=', company.id), ('code','=', 'MISC')], limit=1)

        ## Taxes
        tax_id = False
        if self.tax_channel_doc_id:
            taxes = self.env['account.tax'].sudo().search([('channel_doc_id', '=', self.tax_channel_doc_id), ('company_id', '=', company.id)], limit=1)
            if taxes:
                tax_id = taxes.id

        invoice_line_vals = []
        for line in self.g1_attrs_lines:
            account = self.env['account.account'].sudo().search([('code', '=', line.g1_attrs_seg3), ('company_id', '=', company.id)], limit=1)

            transaction_type_id = False
            line_name = line.g1_attrs_seg10 or ''
            if line.g1_attrs_seg15:
                transaction_type = self.env['transaction.types'].sudo().search([('code', '=', line.g1_attrs_seg15),
                                                                                ('company_id', '=', company.id)],
                                                                               limit=1)

                if transaction_type:
                    line_name = transaction_type.name+' '+line_name
                    transaction_type_id = transaction_type.id
                if line.g1_attrs_seg11:
                    line_name = line_name+'/'+str(line.g1_attrs_seg11)

            line_vals = {
                'name': line_name,
                'quantity': 1,
                'price_unit': line.g1_attrs_amount,
                'display_type': 'product',
                # 'policy_no': line.g1_attrs_seg10,
                # 'transaction_no': line.g1_attrs_seg11,
                'transaction_datetime': line.g1_attrs_seg12,
                'bill_type': line.g1_attrs_seg14,
                'transaction_type_id': transaction_type_id,
                'account_id': account.id,
            }
            if tax_id:
                line_vals['tax_ids'] = [(6, 0, [tax_id])]
            analytic_distribution = {}
            AnalyticAccount = self.env['account.analytic.account']
            if line.g1_attrs_seg2:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg2), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg4:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg4), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg5:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg5), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg6:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg6), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg7:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg7), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg8:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg8), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if line.g1_attrs_seg9:
                analytic_account = AnalyticAccount.sudo().search([('code', '=', line.g1_attrs_seg9), ('company_id', '=', company.id)], limit=1)
                if analytic_account:
                    analytic_distribution[analytic_account.id] = 100
            if analytic_distribution:
                line_vals['analytic_distribution'] = analytic_distribution
            if move_type in ('in_invoice', 'out_invoice'):
                line_vals['price_unit'] = line.g1_attrs_amount
                line_vals['quantity'] = 1
            else:
                if move_type == 'entry':
                    line_vals['debit'] = line.g1_attrs_amount if line.type == 'DB' else 0.0
                    line_vals['credit'] = line.g1_attrs_amount if line.type == 'CR' else 0.0

            invoice_line_vals.append((0, 0, line_vals))

        transaction_type = self.env['transaction.types'].sudo().search([('code','=',self.transaction_type),
                                                                        ('company_id','=',company.id)], limit=1)
        reversed_entry_id = False
        orignal_move = False
        if self.reversal_channel_doc_id:
            orignal_move = self.env['account.move'].sudo().search([('channel_doc_id', '=', self.reversal_channel_doc_id),
                                                         ('company_id', '=', company.id), ('move_type','!=','entry')], limit=1)
            if orignal_move:
                reversed_entry_id = orignal_move.id

        commission_master_id = False
        if self.comm_sales_channel and self.comm_source:
            commission_master_id = self.get_commission_master_id()
        move_vals = {
            'move_type': move_type,
            'partner_id': partner_id,
            'invoice_date': self.submit_date.date(),
            'date': self.submit_date.date(),
            'journal_id': journal.id,
            'payment_reference': self.payment_reference,
            'pay_collection_account': self.pay_collection_account,
            'payment_mode': self.payment_mode,
            'transaction_type_id': transaction_type.id if transaction_type else False,
            'narration': self.comment,
            'channel_doc_id': self.name,
            'company_id': company.id,
            'invoice_payment_term_id': payment_terms_id,
            'insurance_policy_id': insurance_policy.id if insurance_policy else False,
            'transaction_no': self.transaction_no,
            'skip_validation': True,
            
        }
        if currency:
            move_vals['currency_id'] = currency.id
        if commission_master_id:
            move_vals['commission_master_id'] = commission_master_id
        if reversed_entry_id:
            move_vals['reversed_entry_id'] = reversed_entry_id
            ref = "Reversal of " + orignal_move.name
            # if self.g1_attrs_seg16:
            #     ref += (' - ' + self.g1_attrs_seg16)
            move_vals['ref'] = ref
        if move_type == 'out_refund':
            if orignal_move:
                ref = 'Credit Note of '+ orignal_move.name
                # ref += (' - ' + line.g1_attrs_seg16) if line.g1_attrs_seg16 else ''
            else:
                ref = "Open Credit Note"
                ref += (' - ' + line.g1_attrs_seg16) if line.g1_attrs_seg16 else ''
            move_vals['ref'] = ref
        
        if move_type in ('in_invoice', 'out_invoice', 'out_refund', 'in_refund'):
            move_vals['invoice_line_ids'] = invoice_line_vals
        elif move_type == 'entry':
            move_vals['line_ids'] = invoice_line_vals

        return move_vals

    def action_open_account_move(self):
        mapping = self.env['channel.accountmove.mapping'].sudo().search([('feed_id', '=', self.id)], limit=1)
        if mapping and mapping.odoo_id:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Partner',
                'view_mode': 'form',
                'res_model': 'account.move',
                'res_id': mapping.odoo_id.id,
            }

    def action_open_account_move_mapping(self):
        mapping = self.env['channel.accountmove.mapping'].search([('feed_id', '=', self.id)], limit=1)
        if mapping:
            return {
                'type': 'ir.actions.act_window',
                'name': 'Partner Mapping',
                'view_mode': 'form',
                'res_model': 'channel.accountmove.mapping',
                'res_id': mapping.id,
            }


class AccountMoveLineFeed(models.Model):
    _name = 'account.move.line.feed'
    _description = 'account.move.line.feed'

    feed_id = fields.Many2one("account.move.feed", ondelete="cascade")
    type = fields.Selection([
        ('CR', 'Credit'),
        ('DB', 'Debit'),
    ], readonly=True, string="JE Line Type", help='This can be used in Journal Entry line creation.')
    g1_attrs_amount = fields.Float("Amount", readonly=True)
    g1_attrs_seg1 = fields.Selection([('01', 'Tawuniya'), ('06', 'Tree')], string="Company Code/Seg1", readonly=True)
    g1_attrs_seg2 = fields.Char("Cost Center/Seg2", readonly=True)
    g1_attrs_seg3 = fields.Char("GL Code/Seg3", readonly=True)
    g1_attrs_seg4 = fields.Char("Line of Business/Seg4", readonly=True)
    g1_attrs_seg5 = fields.Char("Region and Sales Office/Seg5", readonly=True)
    g1_attrs_seg6 = fields.Char("InterCompany/Seg6", readonly=True)
    g1_attrs_seg7 = fields.Char("Nationality/Seg7", readonly=True)
    g1_attrs_seg8 = fields.Char("Future 1/Seg8", readonly=True)
    g1_attrs_seg9 = fields.Char("Future 2/Seg9", readonly=True)
    g1_attrs_seg10 = fields.Char(related='feed_id.policy_no', string="Policy No/Seg10", store=True, copy=False, readonly=True)
    g1_attrs_seg11 = fields.Char(related='feed_id.transaction_no', string="Transaction No/Seg11", store=True, copy=False, readonly=True)
    g1_attrs_seg12 = fields.Datetime("Date time of the Transaction/Seg12", readonly=True)
    g1_attrs_seg13 = fields.Char("Claim Number of the transaction/Seg13", readonly=True)
    g1_attrs_seg14 = fields.Char("Bill Type/Seg14", readonly=True)
    g1_attrs_seg15 = fields.Char("Transaction Type/Seg15", readonly=True)
    g1_attrs_seg16 = fields.Char("Reversal Reason/Seg16", readonly=True)
