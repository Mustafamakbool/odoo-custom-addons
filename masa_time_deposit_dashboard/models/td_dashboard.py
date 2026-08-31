# -*- coding: utf-8 -*-
from collections import OrderedDict, defaultdict

from odoo import api, fields, models


class TdDashboard(models.TransientModel):
    _name = 'td.dashboard'
    _description = 'Time Deposit Dashboard Data Provider'

    @api.model
    def get_dashboard_data(self, date_from=None, date_to=None, bank_ids=None,
                           maturity_from=None, maturity_to=None):
        TD = self.env['time.deposit']
        today = fields.Date.context_today(self)
        domain = []
        # Start Date range (quick period buttons / custom).
        if date_from:
            domain.append(('start_date', '>=', date_from))
        if date_to:
            domain.append(('start_date', '<=', date_to))
        # Maturity (End Date) range.
        if maturity_from:
            domain.append(('end_date', '>=', maturity_from))
        if maturity_to:
            domain.append(('end_date', '<=', maturity_to))
        # Deposit Type (bank / td.type) multi-select.
        if bank_ids:
            domain.append(('td_type_id', 'in', bank_ids))
        all_tds = TD.search(domain)
        active = all_tds.filtered(lambda t: t.state == 'active')

        # ---- KPIs ----
        active_capital = sum(active.mapped('investment_amount'))
        expected_profit = sum(active.mapped('total_profit'))
        weighted_rate = (
            sum(t.investment_amount * t.rate for t in active) / active_capital
            if active_capital else 0.0
        )
        active_rates = active.mapped('rate')
        min_rate = min(active_rates) if active_rates else 0.0
        max_rate = max(active_rates) if active_rates else 0.0
        uncollected = all_tds.filtered(
            lambda t: t.collection_status == 'uncollected'
            and t.end_date and t.end_date <= today
        )
        uncollected_amount = sum(uncollected.mapped('investment_amount'))

        def month_key(d):
            return (d.year, d.month)

        def month_label(d):
            return d.strftime('%b %Y')

        # ---- (1) Maturities by month (active deposits, by effective end date) ----
        mat = defaultdict(float)
        for t in active:
            end = t.termination_date or t.end_date
            if end:
                mat[month_key(end)] += t.investment_amount
        mat_keys = sorted(mat.keys())
        maturities = {
            'labels': [month_label(fields.Date.to_date('%04d-%02d-01' % k)) for k in mat_keys],
            'values': [round(mat[k], 2) for k in mat_keys],
        }

        # ---- (2) Capital by bank (active) ----
        bank = defaultdict(float)
        for t in active:
            bank[t.td_type_id.name or 'Unknown'] += t.investment_amount
        bank_items = sorted(bank.items(), key=lambda kv: kv[1], reverse=True)
        capital_by_bank = {
            'labels': [b for b, _ in bank_items],
            'values': [round(v, 2) for _, v in bank_items],
        }

        # ---- (3) Expected profit by month (from monthly breakdown, non-draft) ----
        # Restricted to the filtered set so it respects the date range.
        prof = defaultdict(float)
        breakdowns = all_tds.filtered(lambda t: t.state != 'draft').mapped('monthly_breakdown_ids')
        for b in breakdowns:
            if b.date_to:
                prof[month_key(b.date_to)] += b.interest_amount
        prof_keys = sorted(prof.keys())
        profit_by_month = {
            'labels': [month_label(fields.Date.to_date('%04d-%02d-01' % k)) for k in prof_keys],
            'values': [round(prof[k], 2) for k in prof_keys],
        }

        # ---- (4) Deposits by status ----
        status_sel = OrderedDict(TD._fields['state'].selection)
        status_count = defaultdict(int)
        for t in all_tds:
            status_count[t.state] += 1
        by_status = {
            'labels': [lbl for key, lbl in status_sel.items() if status_count.get(key)],
            'values': [status_count[key] for key, lbl in status_sel.items() if status_count.get(key)],
        }

        # ---- (5) Average rate by bank (weighted by capital, active) ----
        bank_cap = defaultdict(float)
        bank_wsum = defaultdict(float)
        for t in active:
            name = t.td_type_id.name or 'Unknown'
            bank_cap[name] += t.investment_amount
            bank_wsum[name] += t.investment_amount * t.rate
        rate_items = sorted(
            ((b, (bank_wsum[b] / bank_cap[b]) if bank_cap[b] else 0.0) for b in bank_cap),
            key=lambda kv: kv[1], reverse=True)
        avg_rate_by_bank = {
            'labels': [b for b, _ in rate_items],
            'values': [round(r, 4) for _, r in rate_items],
        }

        # ---- (6) Collection status (non-draft deposits) ----
        relevant = all_tds.filtered(lambda t: t.state in ('active', 'completed', 'terminated'))
        collected_cnt = len(relevant.filtered(lambda t: t.collection_status == 'collected'))
        uncollected_cnt = len(relevant) - collected_cnt
        collection = {
            'labels': ['Collected', 'Uncollected'],
            'values': [collected_cnt, uncollected_cnt],
        }

        banks = [{'id': b.id, 'name': b.name}
                 for b in self.env['td.type'].search([], order='name')]

        return {
            'currency': self.env.company.currency_id.symbol or '',
            'banks': banks,
            'kpis': {
                'active_capital': round(active_capital, 2),
                'expected_profit': round(expected_profit, 2),
                'avg_rate': round(weighted_rate, 4),
                'min_rate': round(min_rate, 4),
                'max_rate': round(max_rate, 4),
                'active_count': len(active),
                'uncollected_amount': round(uncollected_amount, 2),
            },
            'maturities': maturities,
            'capital_by_bank': capital_by_bank,
            'profit_by_month': profit_by_month,
            'by_status': by_status,
            'avg_rate_by_bank': avg_rate_by_bank,
            'collection': collection,
        }
