/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { DateTimeInput } from "@web/core/datetime/datetime_input";
import { serializeDate } from "@web/core/l10n/dates";
import { Component, onWillStart, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";

const PALETTE = ["#2563eb", "#0ea5e9", "#14b8a6", "#f59e0b", "#ef4444", "#8b5cf6", "#64748b"];
const MAX_BAR = 55; // cap bar thickness so few bars never look oversized

export class TdDashboard extends Component {
    setup() {
        this.orm = useService("orm");
        this.charts = [];
        // Reactive state: dates (luxon DateTime or false) + the fetched data,
        // so KPIs re-render together with the charts on every filter change.
        this.state = useState({ date_from: false, date_to: false, data: null });
        this.refs = {
            maturities: useRef("maturities"),
            bank: useRef("bank"),
            profit: useRef("profit"),
            status: useRef("status"),
            rate: useRef("rate"),
            collection: useRef("collection"),
        };
        onWillStart(async () => {
            this.state.data = await this._fetch();
        });
        onMounted(() => this.renderCharts());
        onWillUnmount(() => this.charts.forEach((c) => c.destroy()));
    }

    _fetch() {
        return this.orm.call("td.dashboard", "get_dashboard_data", [
            this.state.date_from ? serializeDate(this.state.date_from) : null,
            this.state.date_to ? serializeDate(this.state.date_to) : null,
        ]);
    }

    async _reload() {
        this.state.data = await this._fetch();
        this.charts.forEach((c) => c.destroy());
        this.charts = [];
        this.renderCharts();
    }

    onFromChange(date) {
        this.state.date_from = date || false;
    }

    onToChange(date) {
        this.state.date_to = date || false;
    }

    onApply() {
        this._reload();
    }

    onClear() {
        this.state.date_from = false;
        this.state.date_to = false;
        this._reload();
    }

    fmtMoney(v) {
        v = v || 0;
        const abs = Math.abs(v);
        if (abs >= 1e6) return (v / 1e6).toFixed(2) + "M";
        if (abs >= 1e3) return (v / 1e3).toFixed(1) + "k";
        return v.toFixed(0);
    }

    _make(ref, config) {
        if (!ref.el || !window.Chart) return;
        this.charts.push(new window.Chart(ref.el, config));
    }

    renderCharts() {
        const d = this.state.data;
        if (!d) return;
        const gridColor = "rgba(0,0,0,0.06)";
        const baseOpts = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: gridColor } },
                y: { grid: { color: gridColor }, beginAtZero: true },
            },
        };
        // Horizontal bars: value axis is X (beginAtZero), category axis is Y.
        const hbarOpts = {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: "y",
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { color: gridColor }, beginAtZero: true },
                y: { grid: { display: false } },
            },
        };

        // (1) Maturities by month - vertical bars
        this._make(this.refs.maturities, {
            type: "bar",
            data: {
                labels: d.maturities.labels,
                datasets: [{ data: d.maturities.values, backgroundColor: PALETTE[0], borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: baseOpts,
        });

        // (2) Capital by bank - doughnut
        this._make(this.refs.bank, {
            type: "doughnut",
            data: {
                labels: d.capital_by_bank.labels,
                datasets: [{ data: d.capital_by_bank.values, backgroundColor: PALETTE }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "62%",
                plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
            },
        });

        // (3) Expected profit by month - line
        this._make(this.refs.profit, {
            type: "line",
            data: {
                labels: d.profit_by_month.labels,
                datasets: [{
                    data: d.profit_by_month.values,
                    borderColor: PALETTE[2],
                    backgroundColor: "rgba(20,184,166,0.15)",
                    tension: 0.3,
                    fill: true,
                    pointRadius: 3,
                }],
            },
            options: baseOpts,
        });

        // (4) Deposits by status - horizontal bars
        this._make(this.refs.status, {
            type: "bar",
            data: {
                labels: d.by_status.labels,
                datasets: [{ data: d.by_status.values, backgroundColor: PALETTE, borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: hbarOpts,
        });

        // (5) Avg rate by bank - horizontal bars
        this._make(this.refs.rate, {
            type: "bar",
            data: {
                labels: d.avg_rate_by_bank.labels,
                datasets: [{ data: d.avg_rate_by_bank.values, backgroundColor: PALETTE, borderRadius: 4, maxBarThickness: MAX_BAR }],
            },
            options: hbarOpts,
        });

        // (6) Collection status - doughnut
        this._make(this.refs.collection, {
            type: "doughnut",
            data: {
                labels: d.collection.labels,
                datasets: [{ data: d.collection.values, backgroundColor: [PALETTE[2], PALETTE[4]] }],
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "62%",
                plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
            },
        });
    }
}

TdDashboard.template = "masa_time_deposit_dashboard.Dashboard";
TdDashboard.components = { DateTimeInput };
registry.category("actions").add("td_dashboard", TdDashboard);
