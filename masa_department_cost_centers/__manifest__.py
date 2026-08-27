{
    'name': 'Masa - Department Cost Centers',
    'version': '17.0.1.0.0',
    'category': 'Accounting/Reporting',
    'summary': 'Cross-tab reporting of vendor bill amounts by Department and Cost Center analytic plans',
    'author': 'Masa',
    'depends': ['account', 'analytic'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_config_parameter_data.xml',
        'views/department_cost_centers_wizard_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
}
