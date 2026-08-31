import base64
import io

from odoo import api, fields, models
from odoo.exceptions import UserError

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None


class TdReportWizard(models.TransientModel):
    _name = 'td.report.wizard'
    _description = 'Time Deposit Report'

    date_mode = fields.Selection(
        selection=[
            ('td_dates', 'Time deposit start / end date'),
            ('accounting', 'Due date (journal entry accounting date)'),
        ],
        string='Print data as of',
        default='td_dates',
        required=True,
    )
    print_as_of = fields.Date(string='Print as of')
    all_data = fields.Boolean(string='All Data', default=True)
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    transaction_type_ids = fields.Many2many(
        comodel_name='td.report.transaction.type',
        string='Type of Transaction',
    )
    collection_filter = fields.Selection(
        selection=[
            ('all', 'All'),
            ('collected', 'Collected'),
            ('uncollected', 'Not Collected'),
        ],
        string='Collection Status',
        default='all',
        required=True,
    )
    bank_ids = fields.Many2many(
        comodel_name='td.type',
        string='Banks',
    )

    @api.onchange('all_data')
    def _onchange_all_data(self):
        if self.all_data:
            self.start_date = False
            self.end_date = False

    @api.onchange('date_mode')
    def _onchange_date_mode(self):
        if self.date_mode == 'accounting':
            self.all_data = False
            self.start_date = False
            self.end_date = False
        else:
            self.print_as_of = False

    @api.constrains('date_mode', 'all_data', 'start_date', 'end_date', 'print_as_of')
    def _check_date_filter(self):
        for wizard in self:
            if wizard.date_mode == 'accounting':
                if not wizard.print_as_of:
                    raise UserError('Please set the "Print as of" date.')
            elif not wizard.all_data:
                if not wizard.start_date or not wizard.end_date:
                    raise UserError('Please set both Start Date and End Date, or check All Data.')
                if wizard.end_date < wizard.start_date:
                    raise UserError('End Date must be after Start Date.')

    def action_print(self):
        self.ensure_one()
        self._check_date_filter()

        xlsx_data = self._build_report()
        attachment = self.env['ir.attachment'].create({
            'name': 'TD_Report.xlsx',
            'type': 'binary',
            'datas': base64.b64encode(xlsx_data),
            'res_model': self._name,
            'res_id': self.id,
        })
        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }

    def _build_report(self):
        rows = self._collect_rows()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('TD Report')

        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#D9E1F2',
            'border': 1,
            'align': 'center',
            'valign': 'vcenter',
            'font_name': 'Arial',
        })
        info_label_format = workbook.add_format({'bold': True, 'font_name': 'Arial'})
        info_value_format = workbook.add_format({'font_name': 'Arial'})
        base_format = workbook.add_format({'font_name': 'Arial', 'border': 1})
        date_format = workbook.add_format({'font_name': 'Arial', 'border': 1, 'num_format': 'yyyy-mm-dd'})
        number_format = workbook.add_format({'font_name': 'Arial', 'border': 1, 'num_format': '#,##0.00'})
        percent_format = workbook.add_format({'font_name': 'Arial', 'border': 1, 'num_format': '0.0000'})
        link_format = workbook.add_format({
            'font_name': 'Arial', 'border': 1, 'font_color': 'blue', 'underline': 1,
        })

        # --- Info block: who printed, when, and with which filters. ---
        info_lines = [
            ('Printed by:', self.env.user.name),
            ('Printed on:', self._now_label()),
            ('Applied filters:', self._filters_summary()),
        ]
        for info_idx, (label, value) in enumerate(info_lines):
            sheet.write(info_idx, 0, label, info_label_format)
            sheet.write(info_idx, 1, value, info_value_format)
        header_row = len(info_lines) + 1  # one blank row between info and table

        headers = [
            '#', 'Date of TD', 'Due Date', 'Odoo Link', 'TD Number', 'TD Status',
            'Type of Transaction', 'Bank Name', 'Rate', 'Bank Ref.', 'Doc. Ref. No.',
            'Account Name Dr', 'Account Name Cr', 'Capital', 'Profit', 'Total',
            'TD Month', 'TD Q', 'TD Year', 'DUE Month', 'DUE Year', 'TD DUE Q',
            'Status of Collection', 'Date', 'Entry Status',
        ]
        for col, title in enumerate(headers):
            sheet.write(header_row, col, title, header_format)

        for row_idx, row in enumerate(rows, start=1):
            excel_row = header_row + row_idx
            sheet.write(excel_row, 0, row_idx, base_format)
            sheet.write_datetime(excel_row, 1, row['date_of_td'], date_format)
            sheet.write_datetime(excel_row, 2, row['due_date'], date_format)
            sheet.write_url(excel_row, 3, row['odoo_url'], link_format, row['odoo_link'])
            sheet.write(excel_row, 4, row['td_number'], base_format)
            sheet.write(excel_row, 5, row['td_status'], base_format)
            sheet.write(excel_row, 6, row['transaction_type'], base_format)
            sheet.write(excel_row, 7, row['bank_name'], base_format)
            sheet.write(excel_row, 8, row['rate'], percent_format)
            sheet.write(excel_row, 9, row['bank_reference'], base_format)
            sheet.write(excel_row, 10, row['deposit_reference'], base_format)
            sheet.write(excel_row, 11, row['account_dr'], base_format)
            sheet.write(excel_row, 12, row['account_cr'], base_format)
            sheet.write(excel_row, 13, row['capital'], number_format)
            sheet.write(excel_row, 14, row['profit'], number_format)
            sheet.write(excel_row, 15, row['total'], number_format)
            sheet.write(excel_row, 16, row['td_month'], base_format)
            sheet.write(excel_row, 17, row['td_quarter'], base_format)
            sheet.write(excel_row, 18, row['td_year'], base_format)
            sheet.write(excel_row, 19, row['due_month'], base_format)
            sheet.write(excel_row, 20, row['due_year'], base_format)
            sheet.write(excel_row, 21, row['due_quarter'], base_format)
            sheet.write(excel_row, 22, row['status_of_collection'], base_format)
            sheet.write(excel_row, 23, row['date_label'], base_format)
            sheet.write(excel_row, 24, row['entry_status'], base_format)

        sheet.set_column(0, 0, 5)
        sheet.set_column(1, 2, 12)
        sheet.set_column(3, 3, 26)
        sheet.set_column(4, 4, 10)
        sheet.set_column(5, 5, 10)
        sheet.set_column(6, 6, 16)
        sheet.set_column(7, 7, 12)
        sheet.set_column(8, 8, 8)
        sheet.set_column(9, 10, 16)
        sheet.set_column(11, 12, 18)
        sheet.set_column(13, 15, 14)
        sheet.set_column(16, 22, 12)
        sheet.set_column(23, 23, 10)
        sheet.set_column(24, 24, 12)
        sheet.freeze_panes(header_row + 1, 0)

        workbook.close()
        output.seek(0)
        return output.read()

    def _now_label(self):
        """Current date/time in the user's timezone, down to the minute."""
        now_utc = fields.Datetime.now()
        now_user = fields.Datetime.context_timestamp(self, now_utc)
        return now_user.strftime('%Y-%m-%d %H:%M')

    def _filters_summary(self):
        """Human-readable description of every filter applied to this report."""
        self.ensure_one()
        parts = []
        if self.date_mode == 'accounting':
            parts.append('Data as of accounting date up to %s' % (self.print_as_of or ''))
        else:
            if self.all_data:
                parts.append('All time deposits')
            else:
                parts.append('TD start date from %s to %s' % (self.start_date or '', self.end_date or ''))
        if self.transaction_type_ids:
            parts.append('Transaction types: %s' % ', '.join(self.transaction_type_ids.mapped('name')))
        else:
            parts.append('Transaction types: All')
        parts.append('Collection: %s' % dict(self._fields['collection_filter'].selection).get(
            self.collection_filter, self.collection_filter))
        if self.bank_ids:
            parts.append('Banks: %s' % ', '.join(self.bank_ids.mapped('name')))
        else:
            parts.append('Banks: All')
        return ' | '.join(parts)

    @staticmethod
    def _quarter_of(date_value):
        return '%sQ' % (((date_value.month - 1) // 3) + 1)

    def _build_move_url(self, move):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return '%s/web#id=%s&model=account.move&view_type=form' % (base_url, move.id)

    def _collect_rows(self):
        self.ensure_one()
        rows = []

        domain = []
        # Time-deposit start/end date window only applies in 'td_dates' mode.
        if self.date_mode == 'td_dates' and not self.all_data:
            domain += [('start_date', '>=', self.start_date), ('start_date', '<=', self.end_date)]
        if self.bank_ids:
            domain += [('td_type_id', 'in', self.bank_ids.ids)]

        allowed_types = self.transaction_type_ids.mapped('code')
        include_capital = not allowed_types or 'capital' in allowed_types
        include_profit = not allowed_types or 'profit' in allowed_types

        time_deposits = self.env['time.deposit'].search(domain, order='start_date asc, id asc')

        for td in time_deposits:
            maturity_move = td.move_ids.filtered(lambda m: m.ref and 'Maturity' in m.ref)
            collected = bool(maturity_move) and all(m.state == 'posted' for m in maturity_move)
            status_of_collection = 'Collected' if collected else 'Not collected'

            # Effective due date is read from the Maturity entry's own accounting
            # date, so it always reflects the current state (after a termination
            # or any edit that moved/rebuilt the maturity), not the stale
            # end_date. Falls back to end_date if there is no maturity entry yet.
            effective_due_date = (maturity_move[:1].date if maturity_move else False) or td.end_date

            # Collection filter is a per-TD filter.
            if self.collection_filter == 'collected' and not collected:
                continue
            if self.collection_filter == 'uncollected' and collected:
                continue

            if include_capital:
                deposit_move = td.move_ids.filtered(lambda m: m.ref and 'Deposit' in m.ref)
                for move in deposit_move:
                    if not self._move_passes_accounting_date(move):
                        continue
                    rows.append(self._build_row(td, move, 'Capital', status_of_collection,
                                                 capital=td.investment_amount, profit=0.0,
                                                 due_date=effective_due_date))

            if include_profit:
                for breakdown in td.monthly_breakdown_ids.sorted('date_from'):
                    if not breakdown.move_id:
                        continue
                    if not self._move_passes_accounting_date(breakdown.move_id):
                        continue
                    rows.append(self._build_row(td, breakdown.move_id, 'Profit TD', status_of_collection,
                                                 capital=0.0, profit=breakdown.interest_amount,
                                                 due_date=breakdown.date_to))
        return rows

    def _move_passes_accounting_date(self, move):
        """In accounting-date mode, keep only entries whose accounting date is
        on or before the chosen 'Print as of' date. Every other report rule
        (e.g. Maturity entries are never printed) stays untouched."""
        self.ensure_one()
        if self.date_mode != 'accounting':
            return True
        return bool(move.date) and move.date <= self.print_as_of

    def _build_row(self, td, move, transaction_type, status_of_collection, capital, profit, due_date):
        # Date of TD (+ TD Month/Q/Year) reads from the TD's Start Date.
        td_date = td.start_date
        # Due Date (+ DUE Month/Year/Q + label) reads from the journal entry's
        # own accounting date.
        entry_date = move.date
        account_dr = ''
        account_cr = ''
        for line in move.line_ids:
            if line.debit > 0 and not account_dr:
                account_dr = line.account_id.name
            elif line.credit > 0 and not account_cr:
                account_cr = line.account_id.name

        return {
            'date_of_td': td_date,
            'due_date': entry_date,
            'odoo_link': move.name or '/',
            'odoo_url': self._build_move_url(move),
            'td_number': td.name,
            'td_status': dict(td._fields['state'].selection).get(td.state, td.state),
            'transaction_type': transaction_type,
            'bank_name': td.td_type_id.name,
            'rate': td.rate,
            'bank_reference': td.bank_reference or '',
            'deposit_reference': td.deposit_reference or '',
            'account_dr': account_dr,
            'account_cr': account_cr,
            'capital': capital,
            'profit': profit,
            'total': capital + profit,
            'td_month': td_date.strftime('%b'),
            'td_quarter': self._quarter_of(td_date),
            'td_year': td_date.year,
            'due_month': entry_date.strftime('%b'),
            'due_year': entry_date.year,
            'due_quarter': self._quarter_of(entry_date),
            'status_of_collection': status_of_collection,
            'date_label': entry_date.strftime('%b %y'),
            'entry_status': dict(move._fields['state'].selection).get(move.state, move.state),
        }


class TdReportTransactionType(models.Model):
    _name = 'td.report.transaction.type'
    _description = 'TD Report Transaction Type Filter'

    name = fields.Char(required=True)
    code = fields.Char(required=True)
