{
    'name': 'Tree Analytic',
    'version': '17.0.1.0.0',
    'category': 'Accounting',
    'summary': 'Auto-apply analytic distribution based on PO buyer department',
    'depends': ['analytic', 'account', 'purchase', 'hr','purchase_ext'],
    'data': [
        'views/account_analytic_distribution_model_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
