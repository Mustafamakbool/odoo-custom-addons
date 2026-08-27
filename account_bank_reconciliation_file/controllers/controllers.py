# -*- coding: utf-8 -*-
# from odoo import http


# class AccountBankReconciliationFile(http.Controller):
#     @http.route('/account_bank_reconciliation_file/account_bank_reconciliation_file', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/account_bank_reconciliation_file/account_bank_reconciliation_file/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('account_bank_reconciliation_file.listing', {
#             'root': '/account_bank_reconciliation_file/account_bank_reconciliation_file',
#             'objects': http.request.env['account_bank_reconciliation_file.account_bank_reconciliation_file'].search([]),
#         })

#     @http.route('/account_bank_reconciliation_file/account_bank_reconciliation_file/objects/<model("account_bank_reconciliation_file.account_bank_reconciliation_file"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('account_bank_reconciliation_file.object', {
#             'object': obj
#         })

