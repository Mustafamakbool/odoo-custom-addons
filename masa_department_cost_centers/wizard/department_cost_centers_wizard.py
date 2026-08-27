import base64
import io
from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import UserError

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

DEPARTMENT_PLAN_PARAM = 'masa_department_cost_centers.department_plan_id'
COST_CENTER_PLAN_PARAM = 'masa_department_cost_centers.cost_center_plan_id'

HEADER_BG = '#1F4E4C'
TOTAL_BG = '#D9E5E4'


class DepartmentCostCentersWizard(models.TransientModel):
    _name = 'department.cost.centers.wizard'
    _description = 'Department Cost Centers Excel Report Wizard'

    date_from = fields.Date(string='Date From', required=True)
    date_to = fields.Date(string='Date To', required=True)
    filter_posted = fields.Boolean(string='Posted', default=True)
    filter_draft = fields.Boolean(string='Draft', default=False)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        today = fields.Date.context_today(self)
        res.setdefault('date_from', today.replace(day=1))
        res.setdefault('date_to', today)
        return res

    def _get_selected_states(self):
        states = []
        if self.filter_posted:
            states.append('posted')
        if self.filter_draft:
            states.append('draft')
        if not states:
            raise UserError(_("Please select at least one status (Posted and/or Draft)."))
        return states

    def action_export_xlsx(self):
        self.ensure_one()

        if xlsxwriter is None:
            raise UserError(_("The 'xlsxwriter' Python library is not installed on this server."))

        if self.date_from > self.date_to:
            raise UserError(_("Date From must be before Date To."))

        report_data = self._get_report_data()
        xlsx_bytes = self._build_xlsx(report_data)

        attachment = self.env['ir.attachment'].create({
            'name': 'Department_Cost_Centers_%s_%s.xlsx' % (self.date_from, self.date_to),
            'type': 'binary',
            'datas': base64.b64encode(xlsx_bytes),
            'res_model': self._name,
            'res_id': self.id,
        })

        return {
            'type': 'ir.actions.act_url',
            'url': '/web/content/%s?download=true' % attachment.id,
            'target': 'self',
        }

    def _get_department_cost_center_plan_ids(self):
        icp = self.env['ir.config_parameter'].sudo()
        department_plan_id = icp.get_param(DEPARTMENT_PLAN_PARAM)
        cost_center_plan_id = icp.get_param(COST_CENTER_PLAN_PARAM)

        if not department_plan_id or not cost_center_plan_id:
            raise UserError(_(
                "Department / Cost Center analytic plans are not configured. "
                "Please set them in Settings > Technical > System Parameters."
            ))

        return int(department_plan_id), int(cost_center_plan_id)

    def _get_report_data(self):
        department_plan_id, cost_center_plan_id = self._get_department_cost_center_plan_ids()
        selected_states = self._get_selected_states()

        AnalyticAccount = self.env['account.analytic.account']
        departments = AnalyticAccount.search([('plan_id', '=', department_plan_id)], order='name')
        cost_centers = AnalyticAccount.search([('plan_id', '=', cost_center_plan_id)], order='name')

        domain = [
            ('move_id.move_type', '=', 'in_invoice'),
            ('parent_state', 'in', selected_states),
            ('display_type', '=', 'product'),
            ('analytic_distribution', '!=', False),
            ('date', '>=', self.date_from),
            ('date', '<=', self.date_to),
        ]
        lines = self.env['account.move.line'].search(domain)

        plan_by_account_id = {}
        # matrix[cost_center_id][department_id] = amount  (top summary row per cost center)
        matrix = defaultdict(lambda: defaultdict(float))
        # account_matrix[cost_center_id][account_code][department_id] = amount  (GL account sub-row)
        account_matrix = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
        # bill_details[cost_center_id][account_code][department_id] = [(bill_name, amount), ...]
        bill_details = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))

        for line in lines:
            account_code = line.account_id.code or _('N/A')

            for key, percentage in line.analytic_distribution.items():
                account_ids = [int(account_id) for account_id in key.split(',')]
                department_id = False
                cost_center_id = False

                for account_id in account_ids:
                    plan_id = plan_by_account_id.get(account_id)
                    if plan_id is None:
                        account = AnalyticAccount.browse(account_id)
                        plan_id = account.plan_id.id
                        plan_by_account_id[account_id] = plan_id
                    if plan_id == department_plan_id:
                        department_id = account_id
                    elif plan_id == cost_center_plan_id:
                        cost_center_id = account_id

                if department_id and cost_center_id:
                    amount = line.price_subtotal * (percentage / 100.0)
                    matrix[cost_center_id][department_id] += amount
                    account_matrix[cost_center_id][account_code][department_id] += amount
                    bill_details[cost_center_id][account_code][department_id].append((line.move_id.name, amount))

        return {
            'departments': departments,
            'cost_centers': cost_centers,
            'matrix': matrix,
            'account_matrix': account_matrix,
            'bill_details': bill_details,
        }

    @staticmethod
    def _department_header_label(department):
        if department.code:
            return '[%s] %s' % (department.code, department.name)
        return department.name

    def _build_xlsx(self, data):
        departments = data['departments']
        cost_centers = data['cost_centers']
        matrix = data['matrix']
        account_matrix = data['account_matrix']
        bill_details = data['bill_details']

        dept_col_index = {department.id: idx + 1 for idx, department in enumerate(departments)}
        total_col = len(departments) + 1

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Department Cost Centers')
        worksheet.outline_settings(symbols_below=False)

        header_format = workbook.add_format({
            'bold': True, 'bg_color': HEADER_BG, 'font_color': 'white',
            'align': 'center', 'valign': 'vcenter', 'border': 1,
        })
        row_header_format = workbook.add_format({
            'bold': True, 'bg_color': HEADER_BG, 'font_color': 'white',
            'valign': 'vcenter', 'border': 1,
        })
        number_format = workbook.add_format({'num_format': '#,##0.00', 'border': 1})
        total_number_format = workbook.add_format({
            'bold': True, 'num_format': '#,##0.00', 'border': 1, 'bg_color': TOTAL_BG,
        })
        total_header_format = workbook.add_format({
            'bold': True, 'border': 1, 'bg_color': TOTAL_BG,
        })
        account_label_format = workbook.add_format({'bold': True, 'indent': 1, 'font_color': '#333333'})
        account_number_format = workbook.add_format({'bold': True, 'num_format': '#,##0.00', 'font_color': '#333333'})
        bill_label_format = workbook.add_format({'italic': True, 'indent': 2, 'font_color': '#777777'})
        bill_number_format = workbook.add_format({'italic': True, 'num_format': '#,##0.00', 'font_color': '#777777'})

        worksheet.freeze_panes(1, 1)

        worksheet.write(0, 0, 'Account Name', header_format)
        for department in departments:
            worksheet.write(0, dept_col_index[department.id], self._department_header_label(department), header_format)
        worksheet.write(0, total_col, 'Total', header_format)

        column_totals = defaultdict(float)
        grand_total = 0.0
        current_row = 1

        for cost_center in cost_centers:
            summary_row = current_row
            worksheet.write(summary_row, 0, cost_center.name, row_header_format)

            row_total = 0.0
            for department in departments:
                amount = matrix.get(cost_center.id, {}).get(department.id, 0.0)
                worksheet.write(summary_row, dept_col_index[department.id], amount, number_format)
                column_totals[department.id] += amount
                row_total += amount

            worksheet.write(summary_row, total_col, row_total, total_number_format)
            grand_total += row_total
            current_row += 1

            account_codes = sorted(account_matrix.get(cost_center.id, {}).keys())

            for account_code in account_codes:
                account_row = current_row
                worksheet.set_row(account_row, None, None, {'level': 1, 'hidden': True})
                worksheet.write(account_row, 0, account_code, account_label_format)

                for department in departments:
                    amount = account_matrix[cost_center.id][account_code].get(department.id, 0.0)
                    worksheet.write(account_row, dept_col_index[department.id], amount, account_number_format)

                current_row += 1

                bill_rows = []
                for department in departments:
                    for bill_name, amount in bill_details.get(cost_center.id, {}).get(account_code, {}).get(department.id, []):
                        bill_rows.append((department, bill_name, amount))

                for department, bill_name, amount in bill_rows:
                    worksheet.set_row(current_row, None, None, {'level': 2, 'hidden': True})
                    worksheet.write(current_row, 0, bill_name, bill_label_format)
                    worksheet.write(current_row, dept_col_index[department.id], amount, bill_number_format)
                    current_row += 1

                if bill_rows:
                    worksheet.set_row(account_row, None, None, {'level': 1, 'hidden': True, 'collapsed': True})

            if account_codes:
                worksheet.set_row(summary_row, None, None, {'collapsed': True})

        worksheet.write(current_row, 0, 'Total', total_header_format)
        for department in departments:
            worksheet.write(current_row, dept_col_index[department.id], column_totals[department.id], total_number_format)
        worksheet.write(current_row, total_col, grand_total, total_number_format)

        worksheet.set_column(0, 0, 34)
        worksheet.set_column(1, total_col, 14)

        workbook.close()
        output.seek(0)
        return output.read()
