from odoo import _, api, fields, models
from odoo.exceptions import UserError, AccessDenied

SELECTION_PARTNER_ID_TYPES = [
        ('TIN', 'Tax Identification Number'),
        ('CRN', 'Commercial Registration Number'),
        ('MOM', 'Momra License'),
        ('MLS', 'MLSD License'),
        ('CR_NUMBER', '700 Number'),
        ('700', '700 Number'),
        ('SAG', 'Sagia License'),
        ('NAID', 'National ID'),
        ('GCC', 'GCC ID'),
        ('IQAMA', 'Iqama Number'),
        ('PAS', 'Passport ID'),
        ('FOREIGN', 'FOREIGN'),
        ('OTH', 'Other ID')
    ]

PAYEE_TYPE = ['policyholder', 'claimant', 'driver', 'others', 'sales_channel', '3rd_party', 'employee', 'ri_stakeholder',
              'surveyor', 'garage', 'lawyer', 'hospital', 'insured', 'beneficiary', 'tpa', 'cedant', 'cpf',
              'joint_insured', 'ri_and_co_insurer', 'ri_broker', 'insurer']

SELECTION_PAYEE_TYPE = [
        ('policyholder', 'POLICYHOLDER'),
        ('claimant', 'CLAIMANT'),
        ('driver', 'DRIVER'),
        ('others', 'OTHERS'),
        ('sales_channel', 'SALES_CHANNEL'),
        ('3rd_party', '3RD_PARTY'),
        ('employee', 'EMPLOYEE'),
        ('ri_stakeholder', 'RI_STAKEHOLDER'),
        ('surveyor', 'SURVEYOR'),
        ('garage', 'GARAGE'),
        ('lawyer', 'LAWYER'),
        ('hospital', 'HOSPITAL'),
        ('insured', 'INSURED'),
        ('beneficiary', 'BENEFICIARY'),
        ('tpa', 'TPA'),
        ('cedant', 'CEDANT'),
        ('cpf', 'CPF'),
        ('joint_insured', 'JOINT_INSURED'),
        ('ri_and_co_insurer', 'RI_AND_CO_INSURER'),
        ('ri_broker', 'RI_BROKER'),
        ('insurer', 'INSURER'),

    ]

class BasePartner(models.AbstractModel):
    _name = 'base.partner'
    _description = 'Base Partner Abstract'

    iqama_number = fields.Char(string="Iqama ID/National ID")
    # customer_type_1 = fields.Selection([
    #         ('policyholder', 'Policyholder'),
    #         ('claimant', 'Claimant'),
    #         ('driver', 'Driver'),
    #         ('others', 'Others')], string="Customer Type 1")
    customer_type_1 = fields.Selection(SELECTION_PAYEE_TYPE, string="Customer Type 1")
    customer_type_2 = fields.Selection([('corp', 'Corp'), ('individual', 'Individual'),], string="Customer Type 2", help='For B2B its corp')
    loyalty_type = fields.Selection([('new', 'New'), ('renewed', 'Renewed'), ('non_renewed', 'Non-Renewed'),], string="loyalty Type")
    dob = fields.Date(string="Date of Birth")
    nationality_country_id = fields.Many2one("res.country", string="Nationality")
    nationality_country = fields.Char( string="Nationality")

    national_address = fields.Char('National Address')
    city = fields.Char('City')
    vip = fields.Boolean("VIP")
    blacklist = fields.Boolean("Blacklist")
    pep = fields.Boolean("PEP (Politically Exposed Person)")
    annual_income = fields.Char("Annual Income")
    marital_status = fields.Selection([('married', 'Married'), ('single', 'Single'),], string="Marital Status")
    gender = fields.Char("Gender")
    aml_check = fields.Boolean('AML Check')
    occupation = fields.Char("Occupation")
    employment_type = fields.Char("Type of Employment")
    previous_insurance_company = fields.Char("Previous Insurance Company")
    creation_date = fields.Date("Date of Customer Account Creation in democ")
    num_of_vehicles = fields.Char("No of Vehicles")
    num_of_motor_policies = fields.Char("No of Motor Policies")
    num_of_motor_claims = fields.Char("No of Motor Claims")
    last_login_date = fields.Date("Date of Last client login")
    otp_login_details_date = fields.Char("Date/Time of Login")
    otp_login_details_success = fields.Char("OTP Login Success")
    beneficiary_name = fields.Char("Beneficiary Name")
    beneficiary_bank = fields.Char("Beneficiary Bank")
    beneficiary_bank_code = fields.Char("Beneficiary Bank Code")
    beneficiary_account_name = fields.Char("Beneficiary Account Name")
    beneficiary_iban = fields.Char("Beneficiary IBAN")
    partner_id_type = fields.Selection(SELECTION_PARTNER_ID_TYPES)


    
