# -*- coding: utf-8 -*-
{
    'name': "Approval Extension",
    'summary': "All the changes related to approval app",
    'author': "isolution",
    'website': "https://ismena.com/",
    'license': 'AGPL-3',
    'category': 'Account',
    'version': '17.0.0.0',
    # any module necessary for this one to work correctly
    'depends': ['approvals', 'approvals_products_amount'],

    # always loaded
    'data': [
        'views/approval_request.xml',
    ],

    'application': False,
    'installable': True,

}
