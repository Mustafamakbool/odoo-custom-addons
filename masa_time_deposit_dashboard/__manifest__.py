# -*- coding: utf-8 -*-
{
    'name': 'Masa - Time Deposit Dashboard',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Analytics dashboard for Time Deposits',
    'author': 'Masa',
    'depends': ['masa_time_deposit', 'web'],
    'data': [
        'security/ir.model.access.csv',
        'views/dashboard_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'web/static/lib/Chart/Chart.js',
            'masa_time_deposit_dashboard/static/src/scss/dashboard.scss',
            'masa_time_deposit_dashboard/static/src/js/dashboard.js',
            'masa_time_deposit_dashboard/static/src/xml/dashboard.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
