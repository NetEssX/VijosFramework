import './app.styl';

// Plain page script — no framework page-object machinery needed. The framework's
// own `*.page.js` discovery only scans vj4/ui, so sites hook in like this.
document.addEventListener('DOMContentLoaded', () => {
  const status = document.getElementById('example-app-status');
  if (status) {
    status.textContent = 'app.js + app.css loaded';
  }
});
