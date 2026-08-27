from odoo import api, fields, models
from odoo import _, api, fields, models
import re



class PartnerFeed(models.Model):
    _inherit = 'partner.feed'
    _description = 'Partner Feed'

    def fetch_record_vals(self):
        vals = super().fetch_record_vals()
        vals.update({
            'name': self.name,
            'iqama_number': self.iqama_number,
            'customer_type_1': self.customer_type_1,
            'customer_type_2': self.customer_type_2,
            'loyalty_type': self.loyalty_type,
            'dob': self.dob,
            'nationality_country': self.nationality_country,
            'nationality_country': self.nationality_country,
            'national_address': self.national_address,
            'city': self.city,
            'vip': self.vip,
            'blacklist': self.blacklist,
            'pep': self.pep,
            'annual_income': self.annual_income,
            'marital_status': self.marital_status,
            'gender': self.gender,
            'aml_check': self.aml_check,
            'occupation': self.occupation,
            'employment_type': self.employment_type,
            'previous_insurance_company': self.previous_insurance_company,
            'creation_date': self.creation_date,
            'num_of_vehicles': self.num_of_vehicles,
            'num_of_motor_policies': self.num_of_motor_policies,
            'num_of_motor_claims': self.num_of_motor_claims,
            'last_login_date': self.last_login_date,
            'otp_login_details_date': self.otp_login_details_date,
            'otp_login_details_success': self.otp_login_details_success,
            'beneficiary_name': self.beneficiary_name,
            'beneficiary_bank': self.beneficiary_bank,
            'beneficiary_account_name': self.beneficiary_account_name,
            'beneficiary_iban': self.beneficiary_iban,
            'ref': self.partner_id_number,
            'company_type': 'company' if self.customer_type_2 == 'corp' else 'person',
            'street': self.street,
            'street2': self.district,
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
        return vals



    def is_valid_email(self, email):
        # Allow the plus (+) sign in the local part of the email
        pattern = r'^[\w\.\+\-]+@[a-zA-Z\d\.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None

    def is_valid_phone(self,phone_number):
        pattern = r'^(\+\d{1,2}\s?)?(\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}$'
        return re.match(pattern, phone_number) is not None

    def write(self,vals):
        
        mapping = self.env['channel.partner.mapping'].search([('feed_id', '=',self.id)], limit=1)
        if mapping:
                if self.state != 'draft':
                    partner_id = mapping.odoo_id                    
                    vals =self.trigger_write_update(vals) 
                    res = super(PartnerFeed, self).write(vals)
                    partner_vals = {'iqama_number' : self.iqama_number,
                                'customer_type_1' : self.customer_type_1,
                                'customer_type_2' : self.customer_type_2,
                                'loyalty_type' : self.loyalty_type,
                                'dob' : self.dob,
#                                'national_address' : self.national_address,
                                'city' : self.city,
                                'vip' : self.vip,
                                'blacklist' : self.blacklist,
                                'annual_income' : self.annual_income,
                                'marital_status' : self.marital_status,
                                'gender' : self.gender,
                                'aml_check' : self.aml_check,
                                'pep' : self.pep,
                                'occupation' : self.occupation,
                                'employment_type' : self.employment_type,
                                'previous_insurance_company' : self.previous_insurance_company,
                                'creation_date' : self.creation_date,
                                'num_of_vehicles' : self.num_of_vehicles,
                                'num_of_motor_policies' : self.num_of_motor_policies,
                                'num_of_motor_claims' : self.num_of_motor_claims,
                                'last_login_date' : self.last_login_date,
                                'otp_login_details_date' : self.otp_login_details_date,
                                'otp_login_details_success' : self.otp_login_details_success,
                                'beneficiary_name' : self.beneficiary_name,
                                'beneficiary_bank' : self.beneficiary_bank,
                                'beneficiary_account_name' : self.beneficiary_account_name,
                                'beneficiary_iban' : self.beneficiary_iban,
                                'name' : self.name,
                                'email' : self.email,
                                'phone' : self.phone,
                                'l10n_sa_edi_plot_identification': self.additional_number, #in l10n_sa_edi
                                'l10n_sa_edi_building_number': self.building_number, #in l10n_sa_edi
                             #   'country_id' : self.country_id,
                        }

                    partner_id.write(partner_vals)
                    return res
                else:
                    res = super(PartnerFeed, self).write(vals)
                    return res


        else:
                res = super(PartnerFeed, self).write(vals)
                return res







    def trigger_write_update(self, vals):
            
            error_counter = 0
            print ("-------------------- vals -=",vals)
            if self.technical_note:
                print(" self.technical_note =",self.technical_note)
                vals['technical_note'] = [self.technical_note + "\n"]
            else:
                vals['technical_note'] = "\n"

            if 'iqama_number' not in  vals :
                if not self.iqama_number:
                    vals['state'] = "error"
                    error_counter += 1
                    vals['technical_note'] =[ vals['technical_note'] [0]+  "\n No_iqama_number_FOUND"]

            if 'name' not in  vals :
                if not self.name:
                    vals['state'] = "error"
                    error_counter += 1
                    vals['technical_note'] =[ vals['technical_note'][0] +  "\n No_NAME_FOUND"]


            if 'email' not in  vals :
                if not self.email:
                    vals['state'] = "error"
                    error_counter += 1
                    vals['technical_note'] = [vals['technical_note'][0] +  "\n No_EMAIL_FOUND"]
                
                    
            if 'phone' not in  vals :
                if not self.phone:
                    vals['state'] = "error"
                    error_counter += 1
                    # vals.technical_note += ", NO_quota_status"
                    bootstrap_cls, message = ("danger", _("No_PHONE_NUMBER_FOUND"))
                    vals['technical_note'] = [vals['technical_note'] [0]+ "\n No_PHONE_NUMBER_FOUND"]
                 
                    
            if 'email' in vals:
                if self.is_valid_email(vals['email']) == False:
                    vals['state'] = "error"
                    error_counter += 1
                    vals['technical_note'] = [vals['technical_note'][0] + "\n ERROR_IN_EMAIL_SYNTAX"]
            else:
                if self.email :
                    if self.is_valid_email(self.email) == False:
                        vals['state'] = "error"
                        error_counter += 1
                        vals['technical_note'] = [vals['technical_note'][0] + "\n ERROR_IN_EMAIL_SYNTAX"]

                    

                  
            if 'phone' in vals :
                print ("------------- vals =",vals)
                if self.is_valid_phone(vals['phone']) == False:
                    vals['state'] = "error"
                    error_counter += 1
                    vals['technical_note'] = [vals['technical_note'][0] +"\n ERROR_IN_PHONE_NUMBER_SYNTAX"]
                    bootstrap_cls, message = ("danger", _("ERROR_IN_PHONE_NUMBER_SYNTAX"))
                    
            else:                  
                if self.phone :
                    if self.is_valid_phone(self.phone) == False:
                        vals['state'] = "error"
                        error_counter += 1
                        vals['technical_note'] = [vals['technical_note'][0] +"\n ERROR_IN_PHONE_NUMBER_SYNTAX"]
                        bootstrap_cls, message = ("danger", _("ERROR_IN_PHONE_NUMBER_SYNTAX"))
                        


                   
            partner_id = None
            if error_counter == 0:
                iqama_number = self.iqama_number 
                if 'iqama_number' in vals:
                    iqama_number = vals['iqama_number']
                
                partner = self.env['res.partner'].search([('iqama_number', '=', iqama_number)])
                if partner:
                    partner_id = partner
                  #  vals['partner_id'] = partner.id
                   # partner_id.write(partner_vals)
                    vals['state'] = "done"
                    if self.technical_note:
                        vals['technical_note'] = [self.technical_note[0] +"\n -"+"\n The Record has been Successfully applied on the CRM"]
                    else:
                        vals['technical_note'] = ["\n -"+"\n The Record has been Successfully applied on the CRM"]
                else:
                  #  partner_id = self.env['res.partner'].create(partner_vals)
                    vals['state'] = "done"
                    if self.technical_note:
                        vals['technical_note'] =[self.technical_note [0]+"\n -"+"\n The Record has been Successfully applied on the CRM"]
                    else:
                        vals['technical_note'] =["\n-"+"\n The Record has been Successfully applied on the CRM"]
            print ("ooooooo")
            return vals

