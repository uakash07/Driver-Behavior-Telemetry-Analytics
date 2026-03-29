/* ══════════════════════════════════════════════════════════════
   Driver Risk Analytics — Interactive Dashboard JS (v2)
   Uses Chart.js for all visualisations
   ══════════════════════════════════════════════════════════════ */

const COLORS = {
    accent: 'rgba(108,140,255,1)',
    accent2: 'rgba(167,139,250,1)',
    green: 'rgba(52,211,153,1)',
    red: 'rgba(248,113,113,1)',
    amber: 'rgba(251,191,36,1)',
    cyan: 'rgba(34,211,238,1)',
    orange: 'rgba(251,146,60,1)',
};
const DRIVER_COLORS = [COLORS.accent, COLORS.green, COLORS.amber, COLORS.red, COLORS.accent2];

const CHART_DEFAULTS = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
        legend: { labels: { color: '#94a3bf', font: { family: 'Inter' } } },
    },
    scales: {
        x: { ticks: { color: '#5b6b8a' }, grid: { color: 'rgba(99,130,255,0.06)' } },
        y: { ticks: { color: '#5b6b8a' }, grid: { color: 'rgba(99,130,255,0.06)' } },
    },
};

let allTrips = [];

/* ─── Helpers ────────────────────────────────────────────────── */
function scoreColorClass(score) {
    if (score <= 20) return 'score--low';
    if (score <= 45) return 'score--medium';
    if (score <= 70) return 'score--high';
    return 'score--critical';
}
function catBadge(cat) {
    const c = (cat || '').toLowerCase();
    return `<span class="cat-badge cat--${c}">${cat}</span>`;
}
function behaviorBadge(b) {
    const c = (b || '').toLowerCase();
    return `<span class="driver-card__behavior behavior--${c}">${b}</span>`;
}
function trendIcon(dir) {
    if (dir === 'Improving') return '↗ Improving';
    if (dir === 'Deteriorating') return '↘ Deteriorating';
    return '→ Stable';
}
function trendClass(dir) {
    if (dir === 'Improving') return 'trend--improving';
    if (dir === 'Deteriorating') return 'trend--deteriorating';
    return 'trend--stable';
}
function severityIcon(severity) {
    if (severity === 'critical') return '🚨';
    if (severity === 'warning') return '⚠️';
    if (severity === 'info') return 'ℹ️';
    return '✅';
}

/* ─── API fetch ──────────────────────────────────────────────── */
async function fetchJSON(url) {
    const res = await fetch(url);
    return res.json();
}

/* ─── 1) Driver Cards ───────────────────────────────────────── */
async function renderDriverCards() {
    const drivers = await fetchJSON('/api/drivers');
    const container = document.getElementById('driver-cards');
    container.innerHTML = '';

    drivers.forEach((d, i) => {
        const card = document.createElement('div');
        card.className = 'driver-card animate-in';
        card.style.animationDelay = `${i * 0.08}s`;
        card.innerHTML = `
            <div class="driver-card__header">
                <span class="driver-card__id">Driver ${d.driver_id}</span>
                ${behaviorBadge(d.latest_behavior)}
            </div>
            <div class="driver-card__score ${scoreColorClass(d.avg_risk_score)}">
                ${d.avg_risk_score.toFixed(1)}
            </div>
            <div class="driver-card__label">Average Risk Score</div>
            <div class="driver-card__meta">
                <span>🏁 ${d.total_trips} trips</span>
                <span>Latest: ${d.latest_risk_score.toFixed(1)}</span>
                <span class="${trendClass(d.trend_direction)}">${trendIcon(d.trend_direction)}</span>
            </div>
        `;
        container.appendChild(card);
    });

    // Populate all selects (including the new feedback select)
    const selects = [
        document.getElementById('trend-driver-select'),
        document.getElementById('table-driver-select'),
        document.getElementById('feedback-driver-select'),
    ];
    selects.forEach(sel => {
        if (!sel) return;
        if (sel.id === 'table-driver-select') {
            sel.innerHTML = '<option value="all">All Drivers</option>';
        } else {
            sel.innerHTML = '';
        }
        drivers.forEach(d => {
            const opt = document.createElement('option');
            opt.value = d.driver_id;
            opt.textContent = `Driver ${d.driver_id}`;
            sel.appendChild(opt);
        });
    });

    return drivers;
}

/* ─── 2) Risk Trend Chart ───────────────────────────────────── */
let trendChart = null;

async function renderTrendChart(driverId) {
    const data = await fetchJSON(`/api/driver/${driverId}/trend`);
    const trips = data.trips || [];

    const labels = trips.map(t => `Trip ${t.trip_id}`);
    const scores = trips.map(t => t.risk_score);
    const rolling = trips.map(t => t.risk_rolling_avg);

    if (trendChart) trendChart.destroy();

    const ctx = document.getElementById('trendChart').getContext('2d');
    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [
                {
                    label: 'Risk Score',
                    data: scores,
                    borderColor: COLORS.accent,
                    backgroundColor: 'rgba(108,140,255,0.10)',
                    fill: true,
                    tension: 0.35,
                    pointRadius: 4,
                    pointBackgroundColor: COLORS.accent,
                },
                {
                    label: 'Rolling Avg (5)',
                    data: rolling,
                    borderColor: COLORS.amber,
                    borderDash: [6, 3],
                    tension: 0.35,
                    pointRadius: 2,
                },
            ],
        },
        options: {
            ...CHART_DEFAULTS,
            plugins: {
                ...CHART_DEFAULTS.plugins,
                title: {
                    display: true,
                    text: `Driver ${driverId} — Risk Trend (${data.summary?.trend_direction || ''})`,
                    color: '#e8ecf5',
                    font: { size: 14, family: 'Inter', weight: 600 },
                },
            },
            scales: {
                ...CHART_DEFAULTS.scales,
                y: { ...CHART_DEFAULTS.scales.y, min: 0, max: 100, title: { display: true, text: 'Risk Score', color: '#5b6b8a' } },
            },
        },
    });
}

/* ─── 3) Model Performance (supports 3 models) ─────────────── */
let accuracyChart = null;
let cmChart = null;

async function renderModelPerformance() {
    const metrics = await fetchJSON('/api/model/performance');
    const rf = metrics.random_forest || {};
    const gb = metrics.gradient_boosting || {};
    const lr = metrics.logistic_regression || {};

    // Accuracy bar chart (3 models)
    if (accuracyChart) accuracyChart.destroy();
    const ctx1 = document.getElementById('accuracyChart').getContext('2d');

    const modelNames = ['Random Forest'];
    const modelAccs = [rf.accuracy || 0];
    const modelBgs = ['rgba(108,140,255,0.7)'];
    const modelBorders = [COLORS.accent];

    if (gb.accuracy) {
        modelNames.push('Gradient Boosting');
        modelAccs.push(gb.accuracy);
        modelBgs.push('rgba(34,211,238,0.7)');
        modelBorders.push(COLORS.cyan);
    }

    modelNames.push('Logistic Regression');
    modelAccs.push(lr.accuracy || 0);
    modelBgs.push('rgba(167,139,250,0.7)');
    modelBorders.push(COLORS.accent2);

    accuracyChart = new Chart(ctx1, {
        type: 'bar',
        data: {
            labels: modelNames,
            datasets: [{
                label: 'Accuracy',
                data: modelAccs,
                backgroundColor: modelBgs,
                borderColor: modelBorders,
                borderWidth: 1,
                borderRadius: 6,
                barThickness: 50,
            }],
        },
        options: {
            ...CHART_DEFAULTS,
            indexAxis: 'y',
            plugins: { ...CHART_DEFAULTS.plugins, legend: { display: false } },
            scales: {
                x: { ...CHART_DEFAULTS.scales.x, min: 0, max: 1, title: { display: true, text: 'Accuracy', color: '#5b6b8a' } },
                y: { ...CHART_DEFAULTS.scales.y },
            },
        },
    });

    // Confusion matrix (Random Forest)
    const cm = rf.confusion_matrix || [];
    const labels = rf.labels || [];
    if (cm.length && labels.length) {
        renderConfusionMatrix(cm, labels);
    }
}

function renderConfusionMatrix(cm, labels) {
    if (cmChart) cmChart.destroy();

    const data = [];
    const bgColors = [];
    const maxVal = Math.max(...cm.flat(), 1);

    cm.forEach((row, i) => {
        row.forEach((val, j) => {
            data.push({ x: j, y: labels.length - 1 - i, v: val });
            const ratio = val / maxVal;
            bgColors.push(`rgba(108,140,255,${0.15 + ratio * 0.75})`);
        });
    });

    const ctx = document.getElementById('cmChart').getContext('2d');
    cmChart = new Chart(ctx, {
        type: 'bubble',
        data: {
            datasets: [{
                data: data.map(d => ({ x: d.x, y: d.y, r: 8 + (d.v / maxVal) * 28 })),
                backgroundColor: bgColors,
                borderColor: COLORS.accent,
                borderWidth: 1,
            }],
        },
        options: {
            ...CHART_DEFAULTS,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (ctx) => {
                            const d = data[ctx.dataIndex];
                            const actual = labels[labels.length - 1 - d.y];
                            const predicted = labels[d.x];
                            return `Actual: ${actual}, Predicted: ${predicted} → ${d.v}`;
                        },
                    },
                },
            },
            scales: {
                x: {
                    ...CHART_DEFAULTS.scales.x,
                    min: -0.5,
                    max: labels.length - 0.5,
                    ticks: { ...CHART_DEFAULTS.scales.x.ticks, callback: (v) => labels[v] || '' },
                    title: { display: true, text: 'Predicted', color: '#5b6b8a' },
                },
                y: {
                    ...CHART_DEFAULTS.scales.y,
                    min: -0.5,
                    max: labels.length - 0.5,
                    ticks: { ...CHART_DEFAULTS.scales.y.ticks, callback: (v) => labels[labels.length - 1 - v] || '' },
                    title: { display: true, text: 'Actual', color: '#5b6b8a' },
                },
            },
        },
    });
}

/* ─── 4) Feature Importance ─────────────────────────────────── */
let importanceChart = null;

async function renderFeatureImportance() {
    const data = await fetchJSON('/api/model/feature-importance');
    if (!data.length) return;

    const labels = data.map(d => d.feature);
    const values = data.map(d => d.importance);

    const gradient = values.map((_, i) => {
        const ratio = i / values.length;
        return `rgba(${108 + ratio * 60}, ${140 - ratio * 40}, 255, 0.75)`;
    });

    if (importanceChart) importanceChart.destroy();
    const ctx = document.getElementById('importanceChart').getContext('2d');
    importanceChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                label: 'Importance',
                data: values,
                backgroundColor: gradient,
                borderColor: COLORS.accent,
                borderWidth: 1,
                borderRadius: 6,
            }],
        },
        options: {
            ...CHART_DEFAULTS,
            indexAxis: 'y',
            plugins: { ...CHART_DEFAULTS.plugins, legend: { display: false } },
            scales: {
                x: { ...CHART_DEFAULTS.scales.x, title: { display: true, text: 'Importance', color: '#5b6b8a' } },
                y: { ...CHART_DEFAULTS.scales.y },
            },
        },
    });
}

/* ─── 5) Trip Table ─────────────────────────────────────────── */
async function loadAllTrips() {
    allTrips = await fetchJSON('/api/all-trips');
    renderTripTable();
}

function renderTripTable() {
    const driverFilter = document.getElementById('table-driver-select').value;
    const sortKey = document.getElementById('table-sort').value;

    let rows = [...allTrips];
    if (driverFilter !== 'all') {
        rows = rows.filter(r => String(r.driver_id) === driverFilter);
    }
    rows.sort((a, b) => {
        if (sortKey === 'risk_score') return b[sortKey] - a[sortKey];
        return a[sortKey] - b[sortKey];
    });

    const tbody = document.querySelector('#trip-table tbody');
    tbody.innerHTML = rows.map(r => `
        <tr>
            <td>Driver ${r.driver_id}</td>
            <td>${r.trip_id}</td>
            <td>${r.avg_speed?.toFixed(1) ?? '—'}</td>
            <td>${r.max_speed?.toFixed(1) ?? '—'}</td>
            <td>${(r.harsh_braking_rate * 100).toFixed(1)}%</td>
            <td>${(r.sudden_accel_rate * 100).toFixed(1)}%</td>
            <td>${(r.overspeed_rate * 100).toFixed(1)}%</td>
            <td class="${scoreColorClass(r.risk_score)}" style="font-weight:700">${r.risk_score.toFixed(1)}</td>
            <td>${catBadge(r.risk_category)}</td>
            <td>${behaviorBadge(r.behavior_label)}</td>
        </tr>
    `).join('');
}

/* ─── 6) Driver Coaching Feedback ───────────────────────────── */
async function renderDriverFeedback(driverId) {
    const container = document.getElementById('feedback-container');
    container.innerHTML = '<div class="loader">Loading feedback…</div>';

    const feedback = await fetchJSON(`/api/driver/${driverId}/feedback`);
    if (!feedback.length) {
        container.innerHTML = '<div class="loader">No feedback available for this driver.</div>';
        return;
    }

    // Show most recent trips first
    const sorted = [...feedback].sort((a, b) => b.trip_id - a.trip_id);

    container.innerHTML = sorted.map((fb, i) => {
        // Warnings section
        let warningsHTML = '';
        if (fb.warnings && fb.warnings.length > 0) {
            warningsHTML = `
                <div class="feedback-warnings">
                    <div class="feedback-warnings__title">⚠ Issues Detected</div>
                    ${fb.warnings.map(w => `
                        <div class="warning-item ${w.severity === 'critical' ? 'warning-item--critical' : ''}">
                            <div class="warning-item__message">
                                ${severityIcon(w.severity)} ${w.message}
                            </div>
                            ${w.tips && w.tips.length ? `
                                <ul class="warning-item__tips">
                                    ${w.tips.map(tip => `<li>${tip}</li>`).join('')}
                                </ul>
                            ` : ''}
                        </div>
                    `).join('')}
                </div>
            `;
        }

        // Historical comparison section
        let comparisonHTML = '';
        if (fb.historical_comparison && fb.historical_comparison.length > 0) {
            comparisonHTML = `
                <div class="feedback-comparison__title">📊 Compared to Your History</div>
                <div class="feedback-comparison">
                    ${fb.historical_comparison.map(c => {
                let badgeClass = 'comparison-badge--same';
                if (c.direction === 'better than') badgeClass = 'comparison-badge--better';
                if (c.direction === 'worse than') badgeClass = 'comparison-badge--worse';
                return `
                            <span class="comparison-badge ${badgeClass}">
                                <span class="icon">${c.icon}</span>
                                ${c.label}: ${Math.abs(c.pct_change)}% ${c.direction} avg
                            </span>
                        `;
            }).join('')}
                </div>
            `;
        }

        return `
            <div class="feedback-card feedback-card--${fb.overall_severity} animate-in" style="animation-delay:${i * 0.05}s">
                <div class="feedback-card__header">
                    <span class="feedback-card__trip">Trip ${fb.trip_id}</span>
                    <span class="feedback-card__score ${scoreColorClass(fb.risk_score)}">
                        Risk: ${fb.risk_score}
                    </span>
                    <span class="severity-badge severity--${fb.overall_severity}">
                        ${severityIcon(fb.overall_severity)} ${fb.overall_severity}
                    </span>
                </div>
                <div class="feedback-card__summary">${fb.overall_summary}</div>
                ${warningsHTML}
                ${comparisonHTML}
            </div>
        `;
    }).join('');
}

/* ─── Bootstrap ─────────────────────────────────────────────── */
document.addEventListener('DOMContentLoaded', async () => {
    const drivers = await renderDriverCards();
    if (drivers.length) {
        await renderTrendChart(drivers[0].driver_id);
        await renderDriverFeedback(drivers[0].driver_id);
    }
    await Promise.all([
        renderModelPerformance(),
        renderFeatureImportance(),
        loadAllTrips(),
    ]);

    // Event listeners
    document.getElementById('trend-driver-select').addEventListener('change', (e) => {
        renderTrendChart(e.target.value);
    });
    document.getElementById('feedback-driver-select').addEventListener('change', (e) => {
        renderDriverFeedback(e.target.value);
    });
    document.getElementById('table-driver-select').addEventListener('change', renderTripTable);
    document.getElementById('table-sort').addEventListener('change', renderTripTable);
});
