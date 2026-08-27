# -*- coding: utf-8 -*-
{
    'name': "Account Bank Reconciliation File",

    'summary': "Reconcile the payments with file import",

    'description': """
        Reconcile the payments with file import
    """,

    'author': "Palmate",
    'website': "https://www.palmate.sa",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounting',
    'version': '17.0.0.5',
    'license': 'AGPL-3',

    # any module necessary for this one to work correctly
    'depends': ['account', 'account_batch_payment'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'wizard/import_bank_file_view.xml',
        'views/account_move.xml',
        'views/account_payment_view.xml',
        'views/account_batch_payment_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}

