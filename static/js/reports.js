document.addEventListener('DOMContentLoaded', () => {
    const startInput = document.getElementById('date-start');
    const endInput = document.getElementById('date-end');
    const applyBtn = document.getElementById('apply-filter');

    let dealsChart, tasksChart;

    // ✅ Глобальная функция экспорта (доступна из HTML onclick)
    window.exportFile = function(entity) {
        const s = startInput.value;
        const e = endInput.value;
        window.location.href = `/reports/export/${entity}?start=${s}&end=${e}`;
    };

    // ✅ Карта статусов: ключ → {цвет, русское название}
    const STATUS_MAP = {
        'new': { color: '#3b82f6', label: 'Новые' },
        'in_progress': { color: '#f59e0b', label: 'В работе' },
        'done': { color: '#10b981', label: 'Выполнено' },
        'overdue': { color: '#ef4444', label: 'Просрочено' }
    };

    async function loadReports() {
        const start = startInput.value;
        const end = endInput.value;
        
        try {
            const res = await fetch(`/reports/api/summary?start=${start}&end=${end}&_t=${Date.now()}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            const data = await res.json();

            // 📊 Воронка продаж (ЧИСТЫЙ график: только сумма по этапам)
            const dealsCtx = document.getElementById('dealsChart');
            if (dealsCtx) {
                if (dealsChart) dealsChart.destroy();
                
                const validDeals = data.deals.filter(d => d.total > 0);
                
                // ✅ ВНИМАНИЕ: здесь явно указан ключ "data:" перед объектом
                dealsChart = new Chart(dealsCtx.getContext('2d'), {
                    type: 'bar',
                    data: {
                        labels: validDeals.map(d => d.name),
                        datasets: [{
                            label: 'Сумма (₽)',
                            data: validDeals.map(d => d.total),
                            backgroundColor: '#3b82f6',
                            borderRadius: 6,
                            borderSkipped: false
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { 
                            legend: { display: false },
                            tooltip: { 
                                callbacks: { 
                                    label: ctx => ` ${ctx.parsed.y.toLocaleString('ru-RU')} ₽` 
                                } 
                            }
                        },
                        scales: {
                            y: { 
                                beginAtZero: true,
                                ticks: { 
                                    callback: value => (value >= 1000000 ? (value/1000000).toFixed(1) + 'M' : 
                                                       value >= 1000 ? (value/1000).toFixed(0) + 'K' : value) 
                                }
                            }
                        }
                    }
                });
            }

            // ✅ Задачи (исправлены статусы и цвета)
            const tasksCtx = document.getElementById('tasksChart');
            if (tasksCtx) {
                if (tasksChart) tasksChart.destroy();
                
                const validTasks = data.tasks.filter(t => STATUS_MAP[t.status]);
                
                // ✅ ВНИМАНИЕ: здесь явно указан ключ "data:" перед объектом
                tasksChart = new Chart(tasksCtx.getContext('2d'), {
                    type: 'doughnut',
                    data: {
                        labels: validTasks.map(t => STATUS_MAP[t.status].label),
                        datasets: [{
                            data: validTasks.map(t => t.count),
                            backgroundColor: validTasks.map(t => STATUS_MAP[t.status].color),
                            borderWidth: 0,
                            spacing: 2
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        cutout: '75%',
                        plugins: { 
                            legend: { 
                                position: 'bottom',
                                labels: { padding: 15, usePointStyle: true, pointStyle: 'circle' }
                            },
                            tooltip: {
                                callbacks: {
                                    label: ctx => ` ${ctx.label}: ${ctx.parsed} задач`
                                }
                            }
                        }
                    }
                });
            }

            // 👥 Эффективность менеджеров (только админ)
            const perfTbody = document.getElementById('perf-tbody');
            if (perfTbody && window.USER_ROLE === 'admin') {
                if (data.managers && data.managers.length > 0) {
                    perfTbody.innerHTML = data.managers.map(m => `
                        <tr>
                            <td><strong>${m.first_name || ''} ${m.last_name || ''}</strong></td>
                            <td style="color:#10b981; font-weight:500">${m.completed_tasks || 0}</td>
                            <td style="color:#f59e0b; font-weight:500">${m.pending_tasks || 0}</td>
                            <td style="font-weight:600; color:#1e293b">${Number(m.revenue || 0).toLocaleString('ru-RU')} ₽</td>
                        </tr>
                    `).join('');
                } else {
                    perfTbody.innerHTML = '<tr><td colspan="4" style="text-align:center; color:#94a3b8">Нет данных за выбранный период</td></tr>';
                }
            }

        } catch (err) {
            console.error('❌ Ошибка загрузки отчётов:', err);
            const perfTbody = document.getElementById('perf-tbody');
            if (perfTbody) {
                perfTbody.innerHTML = `<tr><td colspan="4" style="color:#ef4444">Ошибка: ${err.message}</td></tr>`;
            }
        }
    }

    applyBtn.onclick = loadReports;
    
    // Инициализация дат по умолчанию
    if (!startInput.value) {
        const d = new Date();
        d.setDate(d.getDate() - 30);
        startInput.value = d.toISOString().split('T')[0];
    }
    if (!endInput.value) {
        endInput.value = new Date().toISOString().split('T')[0];
    }
    
    loadReports();
});