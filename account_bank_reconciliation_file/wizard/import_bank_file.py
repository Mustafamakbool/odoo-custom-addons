# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import pandas as pd
import base64
from io import BytesIO
import logging
_logger = logging.getLogger(__name__)


class ImportBankFile(models.TransientModel):
    _name = 'import.bank.file'
    _description = 'Import Bank File'

    file = fields.Binary('File', required=True)
    file_name = fields.Char('File Name')

    def import_file(self):
        batch = self.env[self._context.get('active_model')].browse(self._context.get('active_id'))
        StatementLine = self.env['account.bank.statement.line']
        account_payments_records = batch.payment_ids
        payments_by_name = {
            payment.name: payment for payment in account_payments_records
        }
        try:
            excel_data = BytesIO(base64.b64decode(self.file))
            df = pd.read_excel(excel_data, engine='openpyxl')
        except Exception as e:
            _logger.error(f"Error reading file: {e}")
            return
        statements_to_create = []
        _logger.info(f"Starting import of {len(df)} lines...")
        count = 0
        for i, row in df.iterrows():
            trans_reference = row.iloc[4]
            uti_number = row.iloc[10]
            child_uti_number = row.iloc[11]
            status = row.iloc[12] or False
            amount = row.iloc[3] or 0.0
            if not trans_reference or not child_uti_number or not status:
                _logger.info(f"Skipping row {i + 1}: Missing critical data (reference, UTI number, or status).")
                continue
            payment = payments_by_name.get(trans_reference)
            if not payment:
                _logger.info(f"Skipping row {i + 1}: No matching payment found for reference '{trans_reference}'.")
                continue
            payment.write({
                'uti_number': uti_number or '',
                'child_uti_number': child_uti_number,
            })
            if status in ['SENT', 'PROCESSED']:
                count += 1
                vals = {
                    'batch_payment_id': batch.id,
                    'date': payment.date,
                    'payment_ref': payment.name,
                    'partner_id': payment.partner_id.id,
                    'journal_id': payment.journal_id.id,
                    'amount': -amount if payment.payment_type == 'outbound' else amount,
                }
                statements_to_create.append(vals)
            elif status == 'REJECTED':
                move_id = payment.move_id
                if move_id.reversal_move_id:
                    continue
                reversal_wizard_id = self.env["account.move.reversal"].with_context(active_model="account.move",
                                                                                    active_ids=move_id.ids).create(
                    {
                        "journal_id": move_id.journal_id.id,
                        "reason": f'Reversal of {move_id.name}',
                        "date": fields.Date.today(),
                        'move_type': move_id.move_type,
                        'company_id': move_id.company_id.id,
                    }
                )
                if reversal_wizard_id:
                    reversal_move_action = reversal_wizard_id.refund_moves()
                    reversal_move_id = self.env[reversal_move_action['res_model']].sudo().browse(
                        reversal_move_action['res_id'])
                    move_id.reverse_payment_voucher_id = reversal_move_id.id
                    if reversal_move_id.state == 'draft':
                        reversal_move_id.with_company(move_id.company_id).action_post()
            else:
                batch.message_post(body=_(f"Status not recognized for row {i + 1}: {status}"))

        StatementLine = StatementLine.sudo().create(statements_to_create)
        if count == len(StatementLine):
            batch.is_file_imported = True
            batch.message_post(body=_("File Imported Successfully"))
