# -*- coding: utf-8 -*-
###################################################################################
#
#  Copyright: Palmate technology March-2024
#
###################################################################################
{
    'name': 'Channel Connector Account',
    'summary': """""",
    'description': """""",
    'category': 'Accounting/Accounting',
    'version': '1.1',
    'author': 'Palmate',
    'website': "",
    'license': 'AGPL-3',


    'depends': ['account','palm_democrance_base_17', 'account_batch_payment', 'account_accountant_batch_payment', 'account_move_tier_validation'],
    'data': [
        # 'security/tree_security.xml',
        'security/ir.model.access.csv',
        'data/ir_cron_data.xml',
        'views/account_move_feed_view.xml',
        'views/channel_account_move_mapping_view.xml',
        'views/account_move_view.xml',
        'views/tax_feed_view.xml',
        'views/channel_tax_mapping_view.xml',
        'views/account_tax_view.xml',
        'views/res_config_settings_views.xml',
        'views/channel_connector_menu.xml',
        'views/insurance_policy_view.xml',
        'views/account_batch_payment_view.xml',
        'views/account_payment_view.xml',
        'views/account_account_view.xml',
        'views/commission_master_view.xml',
    ],

    'images': ['static/description/banner.png'],
    'installable': True,
    'auto_install': False,
    'application': False,
}

### 1. Add partner feed. If any mapping is missing first create the feed and process from there
### 2. need_update- ignore for now