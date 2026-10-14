/* Application-owned static asset, served under /app-static/. */
console.log('example site loaded');

// JSON API demo: GET /api/notes returns Content-Type: application/json.
fetch('/api/notes')
  .then((res) => (res.ok ? res.json() : []))
  .then((notes) => console.log('api/notes ->', notes))
  .catch(() => {});

// Live updates demo (on /demo): sockjs connection registered by connection_route.
const wsStatus = document.getElementById('ws-status');
const wsLog = document.getElementById('ws-log');
if (wsStatus && typeof SockJS !== 'undefined') {
  const sock = new SockJS('/demo/ws');
  sock.onopen = () => {
    wsStatus.textContent = 'connected';
  };
  sock.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.type === 'note-created') {
      const li = document.createElement('li');
      li.textContent = `note created: ${msg.data.title}`;
      wsLog.appendChild(li);
    }
  };
  sock.onclose = () => {
    wsStatus.textContent = 'disconnected';
  };
}

// POST demo (on /demo): plain Handler POST returning rendered markdown.
const previewForm = document.getElementById('preview-form');
if (previewForm) {
  previewForm.addEventListener('submit', async (ev) => {
    ev.preventDefault();
    const body = new URLSearchParams(new FormData(previewForm));
    const res = await fetch('/demo/preview', { method: 'POST', body });
    const data = await res.json();
    document.getElementById('preview-result').innerHTML = data.html;
  });
}
