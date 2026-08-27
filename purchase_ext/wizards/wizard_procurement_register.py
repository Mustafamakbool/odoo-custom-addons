from odoo import models, fields, api
from odoo.exceptions import UserError
import base64
import io
import xlsxwriter


class ProcurementRegisterWizard(models.TransientModel):
    _name = 'procurement.register.wizard'
    _description = 'Procurement Register Report Wizard'

    start_date = fields.Date(string='Start Date', required=True)
    end_date = fields.Date(string='End Date', required=True)
    excel_file = fields.Binary(string='Excel File', readonly=True)
    file_name = fields.Char(string='File Name', size=64)

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for record in self:
            if record.start_date > record.end_date:
                raise UserError("Start Date cannot be after End Date")

    def generate_excel_report(self):
        self.ensure_one()

        # Get all purchase orders in the date range
        orders = self.env['purchase.order'].sudo().search([
            ('order_date', '>=', self.start_date),
            ('order_date', '<=', self.end_date), ('state', 'in', ('purchase', 'done'))
        ], order='order_date')

        if not orders:
            raise UserError("No purchase orders found in the selected date range")

        # Create Excel file in memory
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Procurement Register')

        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1,
            'text_wrap': True
        })

        currency_format = workbook.add_format({
            'num_format': '#,##0.00',
            'align': 'right'
        })

        date_format = workbook.add_format({
            'num_format': 'yyyy-mm-dd',
            'align': 'left'
        })

        # Write headers
        headers = [
            'PO Number', 'Date of Create PO', 'Accrual GL Code', 'Accrual Account Name',
            'Expense GL Code', 'Expense Account Name', 'Order Date', 'Service Received',
            'One Time Service/Period', 'Delivery date', 'Period of the Services',
            'Start Date', 'End Date', 'Description', 'Approval Status', 'Vendor Name',
            'Currency', 'Original Price(sum(line price * Qty))', 'Discount Amount(Value)',
            'PO Amount Excluding Tax/VAT', 'Discount Percentage','Paid Amount Excluding Tax/VAT',
            'Remaining Amount without Tax/VAT', 'Type', 'Amount of Tax/VAT',
            'Vendor Site', 'PR Requester Name', 'Closure Status', 'Department of Requester',
        ]

        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)

            # Adjust column widths
            worksheet.set_column('A:A', 15)
            worksheet.set_column('B:B', 12)
            worksheet.set_column('C:C', 15)
            worksheet.set_column('D:D', 20)
            worksheet.set_column('E:E', 15)
            worksheet.set_column('F:F', 20)
            worksheet.set_column('G:G', 12)
            worksheet.set_column('H:H', 15)
            worksheet.set_column('I:I', 20)
            worksheet.set_column('J:J', 12)
            worksheet.set_column('K:K', 20)
            worksheet.set_column('L:L', 12)
            worksheet.set_column('M:M', 12)
            worksheet.set_column('N:N', 30)
            worksheet.set_column('O:O', 35)
            worksheet.set_column('P:P', 25)
            worksheet.set_column('Q:Q', 10)
            worksheet.set_column('R:T', 20)
            worksheet.set_column('U:U', 20)
            worksheet.set_column('V:V', 20)
            worksheet.set_column('W:W', 20)
            worksheet.set_column('X:X', 20)
            worksheet.set_column('Y:Y', 20)
            worksheet.set_column('Z:Z', 20)
            worksheet.set_column('AA:AA', 20)
            worksheet.set_column('AB:AB', 20)
            worksheet.set_column('AC:AC', 20)

        row = 1
        for order in orders:
            service_received = 'Yes' if any(line.qty_received > 0 for line in order.order_line) else 'No'
            approval_route = ''
            approval_status = {'draft': 'Pending', 'done': 'Approved', 'cancel': 'Cancelled'}
            for approve_line in order.purchase_approve_line:
                approval_route += approve_line.partner_id.name + ' - ' + approval_status[approve_line.state] + '\n'
            for line in order.order_line:
                accrual_account_name = ''
                accrual_account_code = ''
                expense_account_name = ''
                expense_account_code = ''
                service_type = 'One Time' if line.one_time_service else 'Period'
                if line.product_id.accrual_account_id:
                    accrual_account_name = line.product_id.accrual_account_id.name
                    accrual_account_code = line.product_id.accrual_account_id.code
                if line.product_id.property_account_expense_id:
                    expense_account_name = line.product_id.property_account_expense_id.name
                    expense_account_code = line.product_id.property_account_expense_id.code


            # Write row data
                worksheet.write(row, 0, order.name)
                worksheet.write(row, 1, order.create_date.date(), date_format)
                worksheet.write(row, 2, accrual_account_code or '')
                worksheet.write(row, 3, accrual_account_name or '')
                worksheet.write(row, 4, expense_account_code or '')
                worksheet.write(row, 5, expense_account_name or '')
                worksheet.write(row, 6, order.date_order.date(), date_format)
                worksheet.write(row, 7, service_received)
                worksheet.write(row, 8, service_type)
                worksheet.write(row, 9, order.date_approve, date_format)
                worksheet.write(row, 10, (line.end_date - line.start_date) or '', date_format)
                worksheet.write(row, 11, line.start_date or '', date_format)
                worksheet.write(row, 12, line.end_date or '', date_format)
                worksheet.write(row, 13, line.name or '')
                worksheet.write(row, 14, approval_route)
                worksheet.write(row, 15, order.partner_id.name)
                worksheet.write(row, 16, order.currency_id.name)
                worksheet.write(row, 17, line.amount_without_discount, currency_format)
                worksheet.write(row, 18, line.discount_amount, currency_format)
                worksheet.write(row, 19, order.amount_untaxed, currency_format)
                worksheet.write(row, 20, f"{line.discount}%")
                worksheet.write(row, 21, order.paid_amount, currency_format)
                worksheet.write(row, 22, order.remaining_amount, currency_format)
                worksheet.write(row, 23, order.po_type or '')
                worksheet.write(row, 24, order.amount_tax, currency_format)
                worksheet.write(row, 25, order.partner_id.commercial_partner_id.name)
                worksheet.write(row, 26, order.buyer_id.name or '')
                worksheet.write(row, 27, 'Closed' if order.state == 'done' else 'Open')
                worksheet.write(row, 28, order.buyer_id.department_id.name or '')
                row += 1

        # Freeze header row
        worksheet.freeze_panes(1, 0)

        # Add autofilter
        worksheet.autofilter(0, 0, row, len(headers) - 1)

        workbook.close()
        output.seek(0)

        # Save file to wizard
        file_name = "Procurement Register Details.xlsx"
        self.write({
            'excel_file': base64.b64encode(output.read()),
            'file_name': file_name
        })

        return {
            'type': 'ir.actions.act_url',
            'url': 'web/content/?model=procurement.register.wizard&field=excel_file&download=true&id=%s&filename=%s' % (
                self.id, self.file_name),
        }
