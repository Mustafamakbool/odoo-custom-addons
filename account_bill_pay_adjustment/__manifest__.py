# -*- coding: utf-8 -*-
{
    'name': "Account Bill Pay Adjustment",
    'summary': "You have to add total amount and it will adjust the qty accoording to total amount.",
    'author': "isolution",
    'website': "https://ismena.com/",
    'license': 'AGPL-3',
    'category': 'Account',
    'version': '17.0.0.2',
    # any module necessary for this one to work correctly
    'depends': ['account_accountant', 'base_tier_validation', 'uom'],

    # always loaded
    'data': [
        'data/automation.xml',
        'views/account_move_line.xml',
    ],

    'application': False,
    'installable': True,

}
