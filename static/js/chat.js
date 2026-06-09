document.addEventListener('DOMContentLoaded', () => {
    const config = window.CHAT_CONFIG;
    const messagesEl = document.getElementById('messages');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('message-input');
    const convId = document.getElementById('conversation-id').value;
    const submitBtn = form.querySelector('button');

    let loadedMessageIds = new Set();
    let polling = null;
    let isSending = false;

    async function loadMessages() {
        try {
            const res = await fetch(`/chat/api/${convId}/messages?limit=50`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);

            const messages = await res.json();
            if (messages.length === 0) return;

            // Оставляем только те, которых ещё нет в интерфейсе
            const newMessages = messages.filter(m => !loadedMessageIds.has(m.id));
            if (newMessages.length === 0) return;

            // При первой загрузке убираем надпись "Загрузка..."
            if (loadedMessageIds.size === 0) messagesEl.innerHTML = '';

            // Добавляем новые (они приходят в обратном порядке: свежие сверху)
            newMessages.reverse().forEach(msg => {
                appendMessage(msg);
                loadedMessageIds.add(msg.id);
            });

            // Автоскролл, если пользователь уже внизу или это первая загрузка
            const isNearBottom = messagesEl.scrollHeight - messagesEl.scrollTop - messagesEl.clientHeight < 150;
            if (isNearBottom || loadedMessageIds.size <= newMessages.length) {
                scrollToBottom();
            }

            // Помечаем входящие как прочитанные
            await fetch(`/chat/api/${convId}/read`, { method: 'POST' });
        } catch (err) {
            console.error('❌ Ошибка загрузки сообщений:', err);
        }
    }

    function appendMessage(msg) {
        const div = document.createElement('div');
        div.className = `message ${msg.is_mine ? 'mine' : 'their'}`;
        div.innerHTML = `
            <div class="content">${escapeHtml(msg.content)}</div>
            <span class="time">${formatTime(msg.timestamp)}</span>
        `;
        messagesEl.appendChild(div);
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (isSending) return;

        const content = input.value.trim();
        if (!content) return;

        isSending = true;
        input.disabled = true;
        submitBtn.disabled = true;
        submitBtn.textContent = '⏳';

        try {
            const res = await fetch(`/chat/api/${convId}/messages`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({content})
            });

            if (!res.ok) {
                const errData = await res.json();
                alert(`Ошибка отправки: ${errData.error || 'Попробуйте ещё раз'}`);
            } else {
                input.value = ''; // Очищаем поле только после успеха
                // Мгновенно подгружаем сообщение с сервера (без дублей)
                setTimeout(loadMessages, 200);
            }
        } catch (err) {
            console.error('❌ Network error:', err);
            alert('Ошибка сети. Проверьте подключение.');
        } finally {
            isSending = false;
            input.disabled = false;
            submitBtn.disabled = false;
            submitBtn.textContent = '➤';
            input.focus();
        }
    });

    function startPolling() {
        polling = setInterval(loadMessages, config.pollInterval || 3000);
    }

    function scrollToBottom() {
        messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function escapeHtml(str) {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    function formatTime(iso) {
        return new Date(iso).toLocaleTimeString('ru-RU', {hour:'2-digit', minute:'2-digit'});
    }

    // Запуск
    loadMessages().then(startPolling);

    // Очистка интервала при закрытии/переходе
    window.addEventListener('beforeunload', () => {
        if (polling) clearInterval(polling);
    });
});