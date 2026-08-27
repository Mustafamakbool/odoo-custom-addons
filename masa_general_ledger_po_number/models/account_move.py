import re
import logging

from odoo import fields, models, api

_logger = logging.getLogger(__name__)


class AccountMove(models.Model):
    _inherit = "account.move"

    po_number = fields.Char(
        string="PO Number",
        compute="_compute_po_number",
        store=True
    )

    def _extract_po_number_from_ref(self, text):
        if not text:
            return False

        match = re.search(r'PO\s+(P\d+)', text, re.IGNORECASE)
        if match:
            return match.group(1)

        match = re.search(r'PO\s+(\d+)', text, re.IGNORECASE)
        if match:
            return f"P{match.group(1)}"

        match = re.search(r'PO[-/]?(P\d+)', text, re.IGNORECASE)
        if match:
            return match.group(1)

        match = re.search(r'(P\d+)', text, re.IGNORECASE)
        if match:
            return match.group(1)

        return False

    def _extract_bill_number_from_text(self, text):
        if not text:
            return False

        patterns = [
            r'(BILL/\d+/\d+/\d+)',
            r'(BILL/\d+/\d+)',
            r'(INV/\d+/\d+/\d+)',
            r'(RBILL/\d+/\d+/\d+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return False

    @api.depends(
        'purchase_id',
        'invoice_origin',
        'ref',
        'name',
        'invoice_line_ids.purchase_line_id.order_id',
        'invoice_line_ids.name',
        'line_ids.name',
        'narration',
    )
    def _compute_po_number(self):
        # Get all move IDs that need processing
        move_ids = self.ids
        
        if not move_ids:
            return
        
        # Search for move lines that have purchase_line_id for these moves
        move_lines_with_po = self.env['account.move.line'].search([
            ('move_id', 'in', move_ids),
            ('purchase_line_id', '!=', False)
        ])
        
        # Get all move IDs that have purchase_line_id on their lines
        move_ids_with_po_lines = move_lines_with_po.mapped('move_id').ids
        
        # Combine with current move IDs
        all_move_ids = list(set(move_ids + move_ids_with_po_lines))
        
        # Process all moves
        all_moves = self.browse(all_move_ids)
        
        for move in all_moves:
            po_number = False

            # Method 1: direct purchase order on move
            if hasattr(move, 'purchase_id') and move.purchase_id:
                po_number = move.purchase_id.name
                if po_number:
                    move.po_number = po_number
                    continue

            # Method 2: from invoice lines purchase_line_id
            if not po_number:
                pos = move.invoice_line_ids.mapped('purchase_line_id.order_id.name')
                if pos:
                    po_number = ', '.join(pos)
                    if po_number:
                        move.po_number = po_number
                        continue

            # Method 3: from move lines (account.move.line) purchase_line_id
            if not po_number:
                pos = move.line_ids.mapped('purchase_line_id.order_id.name')
                if pos:
                    po_number = ', '.join(pos)
                    if po_number:
                        move.po_number = po_number
                        continue

            # Method 4: try invoice_origin
            if not po_number and move.invoice_origin:
                po = self.env['purchase.order'].search([('name', '=', move.invoice_origin)], limit=1)
                if not po:
                    po = self.env['purchase.order'].search([('name', 'ilike', move.invoice_origin)], limit=1)
                if po:
                    po_number = po.name
                    move.po_number = po_number
                    continue

            # Method 5: extract PO from ALL text sources (ref, name, line names, narration)
            if not po_number:
                text_sources = []
                if move.ref:
                    text_sources.append(move.ref)
                if move.name:
                    text_sources.append(move.name)
                if move.narration:
                    text_sources.append(move.narration)
                # Check all line names (account.move.line)
                for line in move.line_ids:
                    if line.name:
                        text_sources.append(line.name)
                # Check invoice_line_ids
                for line in move.invoice_line_ids:
                    if line.name:
                        text_sources.append(line.name)

                for text in text_sources:
                    candidate = self._extract_po_number_from_ref(text)
                    if candidate:
                        # Try to find the actual PO in database
                        po = self.env['purchase.order'].search([('name', '=', candidate)], limit=1)
                        if not po:
                            po = self.env['purchase.order'].search([('name', 'ilike', candidate)], limit=1)
                        if po:
                            po_number = po.name
                            break
                        else:
                            # If no PO found in DB, still use the extracted value
                            po_number = candidate
                            break

            # Method 6: extract bill number from ref and find PO
            if not po_number:
                ref_value = move.ref or ''
                move_name = move.name or ''
                narration = move.narration or ''
                
                bill_number = self._extract_bill_number_from_text(ref_value)
                if not bill_number:
                    bill_number = self._extract_bill_number_from_text(move_name)
                if not bill_number:
                    bill_number = self._extract_bill_number_from_text(narration)
                if not bill_number:
                    for line in move.line_ids:
                        if line.name:
                            bill_number = self._extract_bill_number_from_text(line.name)
                            if bill_number:
                                break

                if bill_number:
                    bill = self.env['account.move'].search([
                        ('name', '=', bill_number),
                        ('move_type', 'in', ['in_invoice', 'in_refund'])
                    ], limit=1)
                    if bill:
                        if hasattr(bill, 'purchase_id') and bill.purchase_id:
                            po_number = bill.purchase_id.name
                        elif bill.invoice_origin:
                            po_number = self._extract_po_number_from_ref(bill.invoice_origin)
                        else:
                            for bill_line in bill.line_ids:
                                if hasattr(bill_line, 'purchase_line_id') and bill_line.purchase_line_id:
                                    po_number = bill_line.purchase_line_id.order_id.name
                                    if po_number:
                                        break

            # Method 7: try reverse_entry_id
            if not po_number and hasattr(move, 'reverse_entry_id') and move.reverse_entry_id:
                bill = move.reverse_entry_id
                if hasattr(bill, 'purchase_id') and bill.purchase_id:
                    po_number = bill.purchase_id.name
                elif bill.invoice_origin:
                    po_number = self._extract_po_number_from_ref(bill.invoice_origin)

            # Method 8: Try to find bill number in line names
            if not po_number:
                for line in move.line_ids:
                    if line.name:
                        # Try to find a bill number pattern
                        bill_number = self._extract_bill_number_from_text(line.name)
                        if bill_number:
                            bill = self.env['account.move'].search([
                                ('name', '=', bill_number),
                                ('move_type', 'in', ['in_invoice', 'in_refund'])
                            ], limit=1)
                            if bill:
                                if hasattr(bill, 'purchase_id') and bill.purchase_id:
                                    po_number = bill.purchase_id.name
                                    break
                                elif bill.invoice_origin:
                                    po_number = self._extract_po_number_from_ref(bill.invoice_origin)
                                    if po_number:
                                        break

            move.po_number = po_number or False


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    po_number = fields.Char(
        string="PO Number",
        related='move_id.po_number',
        store=False,  # Changed to False to avoid memory issues
        readonly=True,
    )

    line_po_number = fields.Char(
        string="Line PO Number",
        compute="_compute_line_po_number",
        store=True,
    )

    @api.depends('name')
    def _compute_line_po_number(self):
        for line in self:
            if self.env.context.get('install_mode'):
                line.line_po_number = False
                continue
            candidate = False
            if line.name:
                match = re.search(r'P(\d{5,})', line.name, re.IGNORECASE)
                if match:
                    candidate = f"P{match.group(1)}"
            line.line_po_number = candidate
