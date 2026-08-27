{
    'name': 'Masa - Company Access Rights',
    'version': '17.0.1.0.0',
    'category': 'Users & Companies',
    'summary': 'Bundle Menu, Model Access, and Company restriction under one group assignment',
    'description': """
Company Access Rights
======================
Allows an administrator to define, per security group, a set of rules that
each bundle together:
  - A Menu Item to expose
  - A Model with CRUD access rights
  - A Company restriction (record rule) on that model

Any user added to the target group automatically inherits the menu
visibility, the model access rights, and the company-level data restriction,
regardless of any other groups or access rights they may or may not have.
""",
    'author': 'Masa',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'views/company_access_rule_views.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
