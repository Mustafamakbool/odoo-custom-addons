{
    "name": "po pr cycle",
    "summary":"""po pr cycle""",
    "version": "17.0.1.0.1",
    "category": "Accounting",
    "website": "https://masa.sa/",
    'author': 'Masa',
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "depends": [
        "purchase",
        "account",
        "purchase_request",
        "hr",
        "tree_analytic",
        "analytic",
    ],
    "data": [
        'views/purchase_request_line.xml',
        'views/analytic_business_domain.xml',

],
    "installable": True,
    'auto_install': False,
    'license': 'LGPL-3',
}
