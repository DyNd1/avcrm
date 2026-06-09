document.addEventListener('DOMContentLoaded', async () => {
    const setEl = (id, val) => { 
        const el = document.getElementById(id); 
        if (el) el.textContent = val; 
    };
    const feed = document.getElementById('activity-list');

    try {
        const res = await fetch('/api/dashboard/stats');
        if (!res.ok) {
            const errText = await res.text();
            console.error("Server error:", errText);
            throw new Error(`HTTP ${res.status}`);
        }
        const data = await res.json();
        if (data.error) throw new Error(data.error);

        setEl('stat-deals', data.deals_count);
        setEl('stat-value', `${(data.total_value / 1000000).toFixed(1)}M ₽`);
        setEl('stat-conv', `${data.conversion}%`);
        setEl('stat-clients', data.clients_count);

        // 🔹 График этапов (исправлено растягивание)
        const stagesCtx = document.getElementById('stagesChart');
        if (stagesCtx && data.stages && data.stages.length > 0) {
            // Уничтожаем старый график, если есть
            if (window.stagesChartInstance) window.stagesChartInstance.destroy();
            
            window.stagesChartInstance = new Chart(stagesCtx.getContext('2d'), {
                type: 'doughnut',
                data: { 
                    labels: data.stages.map(s => s.name), 
                    datasets: [{ 
                        data: data.stages.map(s => s.count), 
                        backgroundColor: ['#3b82f6', '#10b981', '#f59e0b', '#8b5cf6', '#64748b'], 
                        borderWidth: 0,
                        spacing: 2
                    }] 
                },
                options: { 
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '75%',
                    plugins: { 
                        legend: { position: 'right', labels: { padding: 15, usePointStyle: true } },
                        tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ${ctx.parsed} сделок` } }
                    }
                }
            });
        }

        // 🔹 График динамики (реальные данные из БД)
        const trendCtx = document.getElementById('trendChart');
        if (trendCtx && data.trend_labels) {
            if (window.trendChartInstance) window.trendChartInstance.destroy();
            
            window.trendChartInstance = new Chart(trendCtx.getContext('2d'), {
                type: 'line',
                data: { 
                    labels: data.trend_labels, 
                    datasets: [{ 
                        label: 'Новые сделки',  
                        data: data.trend_values, 
                        borderColor: '#6366f1', 
                        backgroundColor: 'rgba(99, 102, 241, 0.1)', 
                        fill: true, 
                        tension: 0.4,
                        pointBackgroundColor: '#fff',
                        pointBorderColor: '#6366f1',
                        pointBorderWidth: 2,
                        pointRadius: 4,
                        pointHoverRadius: 6
                    }] 
                },
                options: { 
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } }, 
                    scales: { 
                        y: { beginAtZero: true, ticks: { stepSize: 1 }, grid: { color: 'rgba(0,0,0,0.05)' } },
                        x: { grid: { display: false } }
                    },
                    interaction: { mode: 'index', intersect: false }
                }
            });
        }

        // 🔹 Лента активности
        if (feed) {
            feed.innerHTML = data.recent_activity && data.recent_activity.length ? 
                data.recent_activity.map(a => `
                    <li class="feed-item">
                        <div><strong>${a.action}</strong> — ${a.user_email}</div>
                        <div class="feed-meta">${new Date(a.timestamp).toLocaleString('ru-RU')}</div>
                    </li>`).join('') : 
                '<li class="feed-item" style="color:#94a3b8">Нет недавней активности</li>';
        }

    } catch (err) {
        console.error('❌ Ошибка загрузки дашборда:', err);
        if (feed) feed.innerHTML = `<li class="feed-item" style="color:#ef4444;">Ошибка: ${err.message}</li>`;
    }
});