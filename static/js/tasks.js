document.addEventListener('DOMContentLoaded', () => {
    let tasks = [];
    let currentDate = new Date();
    const userId = window.USER_ID || 0;

    const grid = document.getElementById('calendar-grid');
    const modal = document.getElementById('task-modal');
    const form = document.getElementById('task-form');
    const titleEl = document.getElementById('modal-title');
    const deleteBtn = document.getElementById('delete-task-btn');

    document.getElementById('add-task-btn').onclick = () => openModal();
    document.querySelector('.close-modal').onclick = closeModal;
    window.onclick = (e) => { if (e.target === modal) closeModal(); };

    document.getElementById('prev-month').onclick = () => { currentDate.setMonth(currentDate.getMonth() - 1); loadTasks(); };
    document.getElementById('next-month').onclick = () => { currentDate.setMonth(currentDate.getMonth() + 1); loadTasks(); };
    document.getElementById('filter-assignee').onchange = loadTasks;
    document.getElementById('filter-status').onchange = loadTasks;

    form.onsubmit = async (e) => {
        e.preventDefault();
        const id = document.getElementById('task-id').value;
        const payload = {
            title: document.getElementById('task-title').value,
            description: document.getElementById('task-desc').value,
            due_date: document.getElementById('task-due').value,
            assignee_id: parseInt(document.getElementById('task-assignee').value) || userId,
            status: document.getElementById('task-status').value
        };
        try {
            const method = id ? 'PATCH' : 'POST';
            const url = id ? `/tasks/api/${id}` : '/tasks/api';
            await fetch(url, { method, headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
            closeModal();
            loadTasks(); // ✅ Мгновенная перерисовка после сохранения
        } catch (err) { alert('Ошибка сохранения: ' + err.message); }
    };

    deleteBtn.onclick = async () => {
        if(!confirm('Удалить задачу?')) return;
        const id = document.getElementById('task-id').value;
        await fetch(`/tasks/api/${id}`, {method: 'DELETE'});
        closeModal(); loadTasks();
    };

    function openModal(task = null) {
        document.getElementById('task-id').value = task?.id || '';
        document.getElementById('task-title').value = task?.title || '';
        document.getElementById('task-desc').value = task?.description || '';
        // ✅ По умолчанию ставим сегодняшнюю дату, если не указана
        document.getElementById('task-due').value = task?.due_date || new Date().toISOString().split('T')[0];
        document.getElementById('task-assignee').value = task?.assignee_id || userId;
        document.getElementById('task-status').value = task?.status || 'new';
        titleEl.textContent = task ? 'Редактировать задачу' : 'Новая задача';
        deleteBtn.style.display = task ? 'inline-block' : 'none';
        modal.classList.add('open');
    }
    function closeModal() { modal.classList.remove('open'); form.reset(); }

    async function loadTasks() {
        const year = currentDate.getFullYear();
        const month = currentDate.getMonth();
        const start = new Date(year, month, 1).toISOString().split('T')[0];
        const end = new Date(year, month + 1, 0).toISOString().split('T')[0];
        const assignee = document.getElementById('filter-assignee').value;
        const status = document.getElementById('filter-status').value;

        const params = new URLSearchParams({ start, end, _t: Date.now() }); // ✅ Кэш-бастер
        if (assignee) params.set('assignee', assignee);
        if (status) params.set('status', status);

        try {
            const res = await fetch(`/tasks/api?${params}`);
            tasks = await res.json();
            render(); // ✅ Вызов render() строго после получения данных
        } catch (err) { console.error(err); }
    }

    function render() {
        document.getElementById('current-month-year').textContent = currentDate.toLocaleString('ru-RU', { month: 'long', year: 'numeric' });
        const year = currentDate.getFullYear();
        const month = currentDate.getMonth();
        const firstDay = new Date(year, month, 1);
        const lastDay = new Date(year, month + 1, 0);
        const startOffset = (firstDay.getDay() + 6) % 7;
        const daysInMonth = lastDay.getDate();
        const todayStr = new Date().toISOString().split('T')[0];

        const cells = grid.querySelectorAll('.day-cell');
        cells.forEach(c => c.remove());

        for (let i = 0; i < startOffset; i++) {
            const cell = document.createElement('div'); cell.className = 'day-cell other-month'; grid.appendChild(cell);
        }
        for (let d = 1; d <= daysInMonth; d++) {
            const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
            const cell = document.createElement('div');
            cell.className = `day-cell ${dateStr === todayStr ? 'today' : ''}`;
            cell.innerHTML = `<div class="day-num">${d}</div>`;
            cell.onclick = () => openModal({ due_date: dateStr });

            const dayTasks = tasks.filter(t => t.due_date === dateStr);
            dayTasks.forEach(t => {
                const pill = document.createElement('div');
                pill.className = `task-pill ${t.status}`;
                pill.textContent = t.title;
                pill.title = `${t.title}\n${t.assignee_name || 'Без исполнителя'}`;
                pill.onclick = (e) => { e.stopPropagation(); openModal(t); };
                cell.appendChild(pill);
            });
            grid.appendChild(cell);
        }
        const totalCells = startOffset + daysInMonth;
        const remaining = (7 - (totalCells % 7)) % 7;
        for (let i = 0; i < remaining; i++) {
            const cell = document.createElement('div'); cell.className = 'day-cell other-month'; grid.appendChild(cell);
        }
    }

    loadTasks();
});