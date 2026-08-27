# -*- coding: utf-8 -*-
###################################################################################
#
#  Copyright: Palmate technology March-2024
#
###################################################################################
{
    'name': 'Tree Democrance Base',
    'summary': """""",
    'description': """""",
    'category': 'Sales/CRM',
    'version': '1.0',
    'author': 'Palmate',
    'website': "",
    'license': 'AGPL-3',

    'depends': ['mail', 'sales_team', 'account',
                # 'l10n_sa_edi'
                ],

    'data': [
        'security/security_view.xml',
        'security/ir.model.access.csv',
        'views/base_channel_connector_view.xml',
        'views/partner_feed_view.xml',
        'views/channel_partner_mapping_view.xml',
        'views/res_company_view.xml',
        'views/menu_view.xml',
        'views/partner_feed_view_inhr.xml',
        'views/transaction_type_view.xml',
    ],

    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
}
