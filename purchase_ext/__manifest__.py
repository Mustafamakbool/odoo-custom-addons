# -*- coding: utf-8 -*-
{
    'name': "Purchase Extension",
    'summary': "Enhancement in purchase module.",
    'author': "isolution",
    'website': "https://ismena.com/",
    'license': 'AGPL-3',
    'category': 'Account',
    'version': '17.0.0.2',
    # any module necessary for this one to work correctly
    'depends': ['purchase', 'approvals_vendor_bill_creation'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizards/wizard_procurement_register.xml',
        'reports/purchase_report.xml',
        'views/purchase_order.xml',
    ],

    'application': False,
    'installable': True,

}
